"""Crash-recoverable task queue and immutable revisions for private local copies."""
import csv
import json
import os
from pathlib import Path
import sqlite3
import time
import uuid
from .desk_engine import analyze,encode,read,unpack,fingerprint,memory_blob,decode_memory,TYPES,EDITION,LIMIT
from .task import digest,require,parse,canonical
from .model import ModelError

def home():
    return Path(os.environ.get("LOCALAPPDATA",Path.home()))/"IL-LABS"/"AXI"/"workspace-v1"

def create_once(path,content):
    with path.open("xb") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    require(path.read_bytes()==content,"사본 확인 실패")

def regular(path):
    require(not path.is_symlink() and not (hasattr(path,"is_junction") and path.is_junction()),"연결된 작업 폴더는 지원하지 않습니다.")
    if os.name=="nt":
        require(not (path.lstat().st_file_attributes&1024),"연결된 작업 폴더는 지원하지 않습니다.")

class Workspace:
    def __init__(self,root=None):
        self.root=Path(root) if root else home()
        self.root.mkdir(parents=True,exist_ok=True)
        regular(self.root)
        self.db=sqlite3.connect(self.root/"jobs.sqlite",timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
            PRAGMA synchronous=FULL;
            PRAGMA secure_delete=ON;
            CREATE TABLE IF NOT EXISTS job(
              id INTEGER PRIMARY KEY AUTOINCREMENT, created INTEGER, kind TEXT, q TEXT, original BLOB, sha TEXT,
              file TEXT, tests TEXT, memory INTEGER, model TEXT, status TEXT, response TEXT,
              seal TEXT, destination TEXT, expected TEXT, reason TEXT);
            CREATE TABLE IF NOT EXISTS part(job INTEGER,seq INTEGER,body TEXT,signature TEXT,PRIMARY KEY(job,seq));
            CREATE TABLE IF NOT EXISTS learned(
              id INTEGER PRIMARY KEY AUTOINCREMENT, job INTEGER UNIQUE, label TEXT, data BLOB, sha TEXT);
        """)

    def close(self):
        self.db.close()

    def entries(self):
        return self.db.execute("select id,status,kind,q,file,reason from job order by id desc limit 300").fetchall()

    def memories(self):
        return self.db.execute("select id,label,job from learned order by id desc").fetchall()

    def recall(self,n):
        m=self.db.execute("select * from learned where id=?",(n,)).fetchone()
        require(m,"선택한 경험이 삭제되었습니다.")
        return decode_memory(m["data"],m["sha"])

    def enqueue(self,kind,q,*,path="",data="",tests="",memory=None,model=""):
        if kind=="auto":
            from .desk_route import route
            kind=route(q,path,tests,model)
            if kind not in ("draft","work"):model=""
        require(kind in TYPES and 0<len(q.strip())<=2400 and len(tests)<=6000,"요청을 확인하세요.")
        require(not (path and data),"파일과 직접 입력 중 하나만 사용하세요.")
        require(not tests.strip() or kind=="repair","검사 예시는 Python 수정에서만 사용합니다.")
        file=str(Path(path).absolute()) if path else ""
        original=read(file) if file else data.encode()
        require(len(original)<=LIMIT,"입력 크기를 줄여 주세요.")
        unpack(original)
        require(kind not in ("repair","edit","settle") or original,"자료를 선택하세요.")
        if file and kind in ("repair","edit"):
            require(Path(file).suffix.lower() in ((".py",) if kind=="repair" else (".txt",".md",".rst")),
                    "Python은 .py, 문서는 .txt, .md, .rst를 선택하세요.")
        if memory:self.recall(memory)
        with self.db:
            cur=self.db.execute("""insert into job(created,kind,q,original,sha,file,tests,memory,model,status)
                values(?,?,?,?,?,?,?,?,?,'READY')""",(int(time.time()),kind,q.strip(),original,fingerprint(original),file,tests,memory,model.strip()))
            return cur.lastrowid

    def get(self,i):
        j=self.db.execute("select * from job where id=?",(i,)).fetchone()
        require(j and fingerprint(j["original"])==j["sha"],"보관된 입력 확인 실패")
        if j["response"]:
            require(j["seal"] in (self.seal(j,j["response"]),self.seal(j,j["response"],"AXI 0.9.0")),"기록의 지문이 다릅니다.")
        return j

    def seal(self,j,payload,edition=EDITION):
        return digest([edition,*[j[k] for k in ("id","kind","q","tests","sha","file","memory","model")],payload])

    def result(self,i):
        j=self.get(i)
        require(j["response"],"완료된 검사가 없습니다.")
        return parse(j["response"])

    def run(self,i,adapter=None,notify=lambda msg:None,stop=lambda:False):
        from .desk_kit import launch,MODEL
        j=self.get(i)
        if j["model"]==MODEL and adapter is None:
            try:
                with launch(self.root.parent/"models",notify) as managed:
                    return self._run(i,managed,notify,stop)
            except (OSError,ValueError,ModelError) as error:
                if self.get(i)["status"]!="READY":raise
                if j["kind"]=="work":
                    class Unavailable:
                        history=[]
                        def generate(self,q):raise ModelError("offline")
                    return self._run(i,Unavailable())
                raise ValueError("모델을 열지 못해 대기열에 남겼습니다. 4B 모델 준비를 다시 확인하세요. "+str(error)[:120]) from error
        return self._run(i,adapter,notify,stop)

    def _run(self,i,adapter=None,notify=lambda msg:None,stop=lambda:False):
        j=self.get(i)
        require(j["status"]=="READY","이미 처리된 작업입니다.")
        # A process interruption leaves READY in the journal. Analysis has
        # no file writes. On restart the user explicitly resumes it.
        try:
            m=self.recall(j["memory"]) if j["memory"] else None
            if j["kind"]=="draft" and len(j["original"])>6000 and j["model"]:
                from .desk_sections import sections
                out=sections(self,j,adapter,notify,stop)
            else:
                out=analyze(j["kind"],j["q"],unpack(j["original"]),j["tests"],m,j["model"],adapter)
        except (ValueError,TypeError,SyntaxError,RecursionError,ModelError,OSError,OverflowError,csv.Error) as exc:
            out=dict(status="HOLD",summary=("모델을 사용할 수 없습니다. 로컬 실행 상태와 이름을 확인하세요." if isinstance(exc,(ModelError,OSError))
                     else "검토 필요 · "+str(exc)[:300]),after=None,rule=None)
        payload=canonical(out)
        with self.db:
            cur=self.db.execute("update job set response=?,seal=?,status=? where id=? and status='READY'",
                    (payload,self.seal(j,payload),out["status"],i))
            require(cur.rowcount==1,"다른 창에서 처리한 결과가 있습니다.")
            if out["status"]=="DRAFT":self.db.execute("delete from part where job=?",(i,))
        return out

    def approve(self,i):
        j=self.get(i)
        require(j["status"] in ("SOLVED","APPLIED"),"확정한 결과만 기억할 수 있습니다.")
        result=self.result(i)
        blob=memory_blob(result)
        sha=fingerprint(blob)
        decode_memory(blob,sha)
        with self.db:
            self.db.execute("insert or ignore into learned(job,label,data,sha) values(?,?,?,?)",
                         (i,result["task"]+" · "+result["instruction"][:65],blob,sha))
        return self.db.execute("select id from learned where job=?",(i,)).fetchone()[0]

    def forget(self,n):
        with self.db:
            self.db.execute("delete from learned where id=?",(n,))

    def folder(self,i):
        regular(self.root)
        path=self.root/("job-"+str(int(i)))
        path.mkdir(exist_ok=True)
        regular(path)
        return path

    def export(self,i):
        j=self.get(i)
        result=self.result(i)
        dest=self.folder(i)/("report-"+uuid.uuid4().hex[:8]+".json")
        create_once(dest,json.dumps(dict(edition=EDITION,question=j["q"],input_sha256=j["sha"],result=result),
                                  indent=2,ensure_ascii=False).encode())
        return dest

    def material(self,j):
        r=parse(j["response"])
        require(r["status"]=="SOLVED" and r["after"] is not None and j["kind"] in ("repair","edit"),"적용할 사본이 없습니다.")
        return encode(r["after"],j["original"])

    def path(self,j):
        ext=".py" if j["kind"]=="repair" else ".txt"
        return self.folder(j["id"])/("working"+ext)

    def apply(self,i,stop=None):
        j=self.get(i)
        require(j["status"]=="SOLVED","승인할 변경이 없습니다.")
        body=self.material(j)
        path=self.path(j)
        require(not path.exists() and not path.is_symlink(),"같은 이름의 사본이 있습니다.")
        if j["file"]:require(read(j["file"])==j["original"],"요청 후 원본이 바뀌었습니다. 새로 검사하세요.")
        # Verify the exact approved plan again without re-asking a model.
        checked=analyze(j["kind"],j["q"],unpack(j["original"]),j["tests"],self.recall(j["memory"]) if j["memory"] else None)
        require(canonical(checked)==j["response"],"재검증이 다릅니다.")
        with self.db:
            require(self.db.execute("update job set status='WRITING',expected=? where id=? and status='SOLVED'",
                    (fingerprint(body),i)).rowcount==1,"상태 변경")
        if stop=="intent":return
        create_once(path,body)
        if stop=="written":return
        self.reconcile(i)
        return path

    def reconcile(self,i):
        j=self.get(i)
        if j["status"] not in ("WRITING","RESTORING"):return j["status"]
        path=self.path(j)
        moved=path.with_name("approved"+path.suffix)
        def matches(p,sha):
            return p.is_file() and not p.is_symlink() and fingerprint(read(p))==sha
        new="REVIEW"
        if j["status"]=="WRITING":
            if matches(path,j["expected"]):new="APPLIED"
            elif not path.exists() and not path.is_symlink():new="SOLVED"
        elif matches(moved,j["expected"]):
            if not path.exists():create_once(path,j["original"])
            if matches(path,j["sha"]):new="RESTORED"
        elif matches(path,j["expected"]) and not moved.exists():
            new="APPLIED"
        with self.db:
            self.db.execute("update job set status=? where id=? and status=?",(new,i,j["status"]))
        return new

    def restore(self,i,stop=None):
        j=self.get(i)
        require(j["status"]=="APPLIED","복구할 사본이 없습니다.")
        path=self.path(j)
        moved=path.with_name("approved"+path.suffix)
        require(read(path)==self.material(j),"사본에 이후 편집이 있습니다. 복구를 중단했습니다.")
        require(not moved.exists() and not moved.is_symlink(),"이전 사본과 이름이 겹칩니다.")
        with self.db:
            require(self.db.execute("update job set status='RESTORING' where id=? and status='APPLIED'",(i,)).rowcount==1,"상태 변경")
        if stop=="intent":return
        # Keep even edits made between the pre-check and rename.
        if os.name=="nt":
            path.rename(moved)
        else:
            os.link(path,moved,follow_symlinks=False)
            path.unlink()
        if stop=="moved":return
        require(self.reconcile(i)=="RESTORED","파일이 바뀌어 덮어쓰지 않았습니다.")
        return path

    def resume(self):
        pending=self.db.execute("select id from job where status in ('WRITING','RESTORING')").fetchall()
        return [(r[0],self.reconcile(r[0])) for r in pending]

    def queue(self):
        return [r[0] for r in self.db.execute("select id from job where status='READY' order by id")]
