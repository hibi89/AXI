"""Verify the published digest, compare against checkout and run the checked files in a disposable workspace."""
from pathlib import Path
import io,sys,os,json,hashlib,subprocess,tempfile,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"packaging")]
from desk_build import package
from axi.desk_kit import prepare,PACKS,checked
COMMIT="7f5f5db7731c32d534cc9c74cd68f7ef17278164"
WIN=os.name=="nt"

def emit(case,**kw):
    print("R001 "+json.dumps(dict(case=case,os=sys.platform,**kw)),flush=True)

def verify():
    assert __debug__ and os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    folder=ROOT/"desk-dist"/"0.9.1"
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/"AXI 압축 해제"
        for line in (folder/"SHA256SUMS.txt").read_text().splitlines():
            sha,name=line.split()
            raw=(folder/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==sha
            addresses=["https://github.com/hibi89/IL-LABS-VonNeumann/raw/","https://raw.githubusercontent.com/hibi89/IL-LABS-VonNeumann/"]
            ok=0
            for url in addresses:
                try:
                    with urllib.request.urlopen(url+COMMIT+"/desk-dist/0.9.1/"+name,timeout=60) as src:
                        assert src.url.startswith("https://") and src.read(len(raw)+1)==raw
                        emit("public",name=name,domain=url.split("/")[2],sha=sha,size=len(raw),status=src.status)
                        ok+=1
                except OSError as err:
                    emit("public_error",name=name,reason=type(err).__name__,status=getattr(err,"code",0))
            assert ok
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                assert z.testzip() is None
                for k,v in package().items():
                    if k!="SHA256SUMS.txt":assert z.read(k)==v,k
                if WIN==name.endswith("x64.zip"):z.extractall(dst)
        for line in (dst/"SHA256SUMS.txt").read_text().splitlines():
            sha,name=line.split()
            assert hashlib.sha256((dst/name).read_bytes()).hexdigest()==sha
        app=[str(dst/"AXI.exe")] if WIN else [sys.executable,"-I","-B","-X","utf8",str(dst/"AXI.pyz")]
        report=dst/"test.json"
        subprocess.run(app+["--self-check",str(report)],cwd=dst,check=True,timeout=90)
        emit("reopened",details=json.loads(report.read_bytes()))
        if "--model" in sys.argv:
            root=Path(tmp)/"work"
            kit=root/"models"
            prepare(kit,lambda s:print(s,flush=True) if s.endswith("0%") else None)
            emit("ready_model",weights=PACKS[1][1][2])
            note=root/"evidence.json"
            done=subprocess.run(app+["--check-local",str(root),str(note)],cwd=dst,timeout=450)
            if note.is_file():emit("real_user_model",evidence=json.loads(note.read_bytes()))
            done.check_returncode()
            assert json.loads(note.read_bytes())["case"]=="kit_pass"
            with (kit/PACKS[0][0]).open("r+b") as f:f.write(b"XX")
            try:checked(kit/PACKS[0][0],PACKS[0][1])
            except ValueError:emit("kit_damage_hold")
            else:raise RuntimeError("bad kit")
if __name__=="__main__":verify()
