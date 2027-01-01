"""R008: hosted AXI submit -> run -> verified artifact, with optional source checks."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import os, hashlib, json, shutil, subprocess, zipfile, urllib.request, itertools
from contextlib import contextmanager, chdir
from tempfile import TemporaryDirectory
from time import perf_counter as monotonic, sleep, get_clock_info
from axi.__main__ import submit, execute, solve
from axi.task import digest,parse
from axi.evaluate import grade
from speed_index import Index,symbols
from axz_p61 import BINARY,PORT,request,fetch

WIN=sys.platform=="win32"
BIN=("https://github.com/ggml-org/llama.cpp/releases/download/b6500/llama-b6500-bin-win-cpu-x64.zip",
     13992302,"73e00267e852e666a6fce2c3fb7a2603dd1934a37259f3f45c2c1b6983fa605a") if WIN else BINARY
SHA="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328"
URL="https://huggingface.co/ggml-org/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"
FILES=["task.py","assets.py","backend.py","bench.py","evaluate.py","repair.py"]
ARMS=("plain","base","guard")

def emit(case,**kw):
    print("R001 "+json.dumps(dict(case=case,**kw),sort_keys=True),flush=True)

def ms(t):
    return round(1000*(monotonic()-t),3)

def weights(path):
    for attempt in range(3):
        h=hashlib.sha256()
        try:
            with urllib.request.urlopen(URL+"?download=true&trial="+str(attempt),timeout=100) as src,path.open("wb") as dst:
                assert src.status==200 and src.url.startswith("https://")
                while data:=src.read(1<<20):
                    assert dst.tell()+len(data)<2600000000
                    h.update(data)
                    dst.write(data)
        except (OSError,TimeoutError) as err:
            emit("download_retry",kind=type(err).__name__,status=getattr(err,"code",0))
            if attempt==2:
                raise RuntimeError("model download") from None
            sleep(2)
            continue
        assert h.hexdigest()==SHA,(path.stat().st_size,h.hexdigest())
        return

@contextmanager
def runtime(home):
    t=monotonic()
    fetch(BIN,home/"release.zip")
    exe="llama-server.exe" if WIN else "llama-server"
    with zipfile.ZipFile(home/"release.zip") as z:
        for item in z.infolist():
            name=Path(item.filename).name
            if name==exe or name.endswith(".dll") or (name.startswith("lib") and ".so" in name):
                assert name.isascii() and ":" not in name
                path=home/name
                with path.open("xb") as dst:
                    dst.write(z.read(item))
                path.chmod(0o700)
    assert (home/exe).is_file()
    weights(home/"4b.gguf")
    emit("download",sha=SHA,size=(home/"4b.gguf").stat().st_size,binary=BIN[2],ms=ms(t))
    env=dict(HOME=str(home),LD_LIBRARY_PATH=str(home),PATH="/usr/bin:/bin",LANG="C.UTF-8")
    if WIN:
        system=os.environ["SystemRoot"]
        env=dict(SystemRoot=system,WINDIR=system,PATH=str(Path(system)/"System32"),
                 TEMP=str(home),TMP=str(home),USERPROFILE=str(home))
    start=monotonic()
    with (home/"log").open("wb") as log:
        proc=subprocess.Popen([str(home/exe),"-m","4b.gguf","--host","127.0.0.1","--port",str(PORT),
            "-ngl","0","-t","4","-c","1024","-np","1"],cwd=home,env=env,stdin=subprocess.DEVNULL,
            stdout=log,stderr=log)
        try:
            while monotonic()-start<90:
                if proc.poll() is not None:
                    print((home/"log").read_text(errors="replace")[-500:])
                    raise RuntimeError("server exit "+str(proc.returncode))
                try:
                    if request("/health").get("status")=="ok":
                        break
                except (OSError,RuntimeError):
                    pass
                sleep(.25)
            else:
                raise RuntimeError("load timeout")
            emit("ready",ms=ms(start))
            yield
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

class Model:
    def __init__(self):
        self.history=[]

    def generate(self,message):
        prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        t=monotonic()
        out=request("/completion",dict(prompt=prompt,n_predict=80,temperature=0,seed=613,
            cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
            "properties":{"key":{"enum":[["receipt"],["vendor","receipt"]]},
             "duplicate":{"const":"once"},"conflict":{"const":"hold"}},
            "required":["key","duplicate","conflict"],"additionalProperties":False}))
        elapsed=ms(t)
        ts=out["timings"]
        assert not out.get("truncated")
        self.history.append(dict(ms=elapsed,input=ts["prompt_n"],tokens=ts["predicted_n"],
            prefill=ts["prompt_ms"],decode=ts["predicted_ms"],prompt=digest(prompt),answer=digest(out["content"])))
        return parse(out["content"])

def task(i):
    version="settlement.v1"
    rows=[dict(vendor=v,receipt="R"+str(i),cents=100+i+j)
          for v,j in [("A",0),("B",0),("A",int(i%4>=2))]]
    return dict(task_id="trial"+str(i),family="backend.settlement",objective=version,
        requirements=[dict(id="R1",text=version,weight=100,critical=True,acceptance_ref=version)],
        input_refs=[],constraints=dict(offline=True,budget=100,allowed_paths=["result.json"]),
        output_schema=dict(path="result.json",type="object"),environment_fingerprint="cpu",
        risk_class="synthetic",evaluator_version=version,approved_capabilities=["scratch-write"],
        case=dict(identity=("receipt","vendor_receipt")[i%2],conflict="hold",rows=rows))

def bench(root,reference,use_model,n):
    mode="model" if use_model else "rules"
    indexes={a:Index(root,FILES,None,a) for a in ARMS[1:]}
    orders=list(itertools.permutations(ARMS))
    for i in range(n):
        for a in orders[i%6]:
            t=monotonic()
            spec=task(i)
            run=submit(spec)
            start=monotonic()
            misses=0
            if a!="plain":
                index=indexes[a]
                before=index.sel.misses
                for name in FILES:
                    assert index.lookup(name)==reference[name] and len(index.cache)<=4
                misses=index.sel.misses-before
            check=ms(start)
            model=Model() if use_model else None
            try:
                result=execute(run,lambda job:solve(job,model,run_id=run),model)
            except ValueError as e:
                if not model or not model.history:
                    raise
                emit(mode,i=i,arm=a,ok=False,reason=str(e)[:60],total=ms(t),check=check,
                     misses=misses,usage=model.history[0])
                continue
            event=result["events"][-1]
            artifact=parse((Path(".axi/workspaces")/run/"result.json").read_bytes())
            assert digest(artifact)==event["detail"]["artifact"]
            assert grade(spec["case"],artifact)["correct"]
            assert event["state"]==("HOLD" if artifact["status"]=="HOLD" else "COMPLETED")
            if model:
                assert len(model.history)==1
            emit(mode,i=i,arm=a,ok=True,total=ms(t),check=check,misses=misses,
                 usage=model.history[0] if model else {},output=digest(artifact),state=event["state"])
    for idx in indexes.values():
        assert not idx.stats["sent"]
        idx.close()

def main():
    assert __debug__
    with TemporaryDirectory() as tmp,chdir(tmp):
        home=Path(tmp)
        emit("env",resolution=get_clock_info("perf_counter").resolution,os=sys.platform,python=sys.version.split()[0],cpu=os.cpu_count(),
             free_mb=shutil.disk_usage(home).free//1048576,gpu="NOT_RUN")
        root=home/"public"
        root.mkdir()
        for name in FILES:
            shutil.copyfile(ROOT/"src"/"axi"/name,root/name)
        reference={n:symbols((root/n).read_text(encoding="utf8")) for n in FILES}
        bench(root,reference,False,24)
        with runtime(home):
            warm=Model()
            solve(task(100),warm)
            emit("warmup",usage=warm.history[0])
            bench(root,reference,True,12)
        emit("complete",model=36,rules=72)

if __name__=="__main__":
    main()
