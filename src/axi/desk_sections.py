"""Independent sections for long writing requests, resumable after each model call."""
from .task import digest,require
from .desk_engine import analyze,unpack,Local
from .desk_kit import MODEL
from .model import ModelError

def blocks(data,limit=4200):
    # Slice at a Unicode boundary and favor complete paragraphs, preserving exact text.
    raw=data.encode()
    while raw:
        candidate=raw[:limit].decode("utf-8","ignore")
        if len(raw)>limit:
            for marker in ("\n\n","\n",". "," "):
                end=candidate.rfind(marker)
                if end>=len(candidate)//2:
                    candidate=candidate[:end+len(marker)]
                    break
        require(candidate,"빈 입력 조각")
        yield candidate
        raw=raw[len(candidate.encode()):]

class Paused(Exception):pass

def sections(store,job,adapter,notify,stop):
    q=job["q"]
    require(job["model"]==MODEL and adapter is not None,"긴 문서에는 ‘4B 모델 준비’ 후 Qwen3-4B · AXI를 사용하세요.")
    require(len(q.encode())<=1500,"긴 문서의 요청을 1,500바이트 이내로 줄여 주세요.")
    data=unpack(job["original"])
    parts=list(blocks(data))
    require(1<=len(parts)<=80 and "".join(parts)==data,"문서 분할 확인 실패")
    db=store.db
    pieces=[]
    calls=0
    for idx,part in enumerate(parts,1):
        token=digest([job["sha"],job["q"],job["model"],idx,part])
        saved=db.execute("select body,signature from part where job=? and seq=?",(job["id"],idx)).fetchone()
        if saved:
            require(digest([token,saved["body"]])==saved["signature"],"중간 결과 지문이 다릅니다.")
            pieces.append(saved["body"])
            continue
        if stop():raise Paused()
        notify("문서 검토   ·   "+str(idx)+" / "+str(len(parts)))
        # Fresh per-section call budget, single shared managed process.
        engine=Local(adapter.port,adapter.key,adapter.child) if isinstance(adapter,Local) else adapter
        sub="전체 "+str(len(parts))+"개 중 "+str(idx)+"번째 부분만 처리하세요. 다른 부분은 추측하지 마세요. 요청: "+q
        try:
            res=analyze("draft",sub,part,model=MODEL,adapter=engine)
        except (ModelError,OSError,ValueError) as err:
            raise Paused("해당 구간의 모델 응답을 확인하지 못했습니다. 대기 작업 이어서로 재시도하세요.") from err
        require(res["status"]=="DRAFT" and res["calls"]==1,"모델 초안 확인 실패")
        answer=res["summary"].partition("\n\n")[2].strip()
        require(answer,"모델 초안이 비었습니다.")
        calls+=1
        with db:
            db.execute("insert into part(job,seq,body,signature) values(?,?,?,?)",
                       (job["id"],idx,answer,digest([token,answer])))
        pieces.append(answer)
    msg="구간별 초안 · 전체 사실관계와 구간 연결은 미검증\n\n"+"\n\n".join(
        f"[{i}/{len(parts)}]\n{p}" for i,p in enumerate(pieces,1))
    return dict(task="draft",instruction=q,status="DRAFT",summary=msg,after=None,rule=None,reused=False,
                calls=calls,model=MODEL,info={"sections":len(parts),"resumed":len(parts)-calls,"total_calls":len(parts)})
