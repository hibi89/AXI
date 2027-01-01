"""Optional, explicit CPU kit. No network at application start or during installation from a local cache."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,http.client,json,os,secrets,shutil,socket,subprocess,sys,time,urllib.request,zipfile
from .task import require
from .model import ModelError

MODEL="Qwen3-4B · AXI"
WIN=sys.platform=="win32"
BASE="https://github.com/ggml-org/llama.cpp/releases/download/b6500/"
BINARY=(BASE+"llama-b6500-bin-win-cpu-x64.zip",13992302,"73e00267e852e666a6fce2c3fb7a2603dd1934a37259f3f45c2c1b6983fa605a") if WIN else (
        BASE+"llama-b6500-bin-ubuntu-x64.zip",12754315,"716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2")
WEIGHTS=("https://huggingface.co/ggml-org/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
         2497280640,"ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")
PACKS=(("llama-b6500.zip",BINARY),("Qwen3-4B-Q4_K_M.gguf",WEIGHTS))

def present(root):
    return all((root/name).is_file() and (root/name).stat().st_size==spec[1] for name,spec in PACKS)

def checked(path,spec,notify=None):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size==spec[1],
            "4B 모델 준비가 필요합니다. 모델 준비 버튼을 눌러 주세요.")
    with path.open("rb") as f:
        if notify:notify("검증 중 · "+path.name)
        require(hashlib.file_digest(f,"sha256").hexdigest()==spec[2],"모델 또는 실행기 지문 불일치 · 사용을 중단했습니다.")

def prepare(root,notify,stop=lambda:False):
    root.mkdir(exist_ok=True,parents=True)
    require(not root.is_symlink(),"모델 저장 경로를 확인하세요.")
    for name,spec in PACKS:
        dest=root/name
        if dest.exists():
            checked(dest,spec,notify)
            continue
        url,size,sha=spec
        require(shutil.disk_usage(root).free>size+200_000_000,"모델을 준비할 디스크 공간이 부족합니다.")
        with TemporaryDirectory(dir=root) as tmp:
            part=Path(tmp)/"download"
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(url+("?download=true&trial="+str(attempt) if spec==WEIGHTS else ""),timeout=90) as src,part.open("wb") as dst:
                        require(src.status==200 and src.url.startswith("https://"),"내려받기 경로 확인 실패")
                        last=-1
                        while b:=src.read(1<<20):
                            require(not stop(),"모델 준비를 중단했습니다.")
                            require(dst.tell()+len(b)<=size,"수신 크기가 예상보다 큽니다.")
                            dst.write(b)
                            percent=dst.tell()*100//size
                            if percent!=last:
                                notify(name+"   "+str(percent)+"%")
                                last=percent
                    break
                except (http.client.HTTPException,OSError):
                    if attempt==2 or stop():raise
                    time.sleep(1)
            checked(part,spec,notify)
            if not dest.exists():
                os.link(part,dest)
            checked(dest,spec,notify)
    notify("모델 준비 완료 · 다음 실행부터 인터넷 없이 사용 가능")

@contextmanager
def launch(root,notify=lambda msg:None):
    for name,spec in PACKS:checked(root/name,spec,notify)
    executable="llama-server.exe" if WIN else "llama-server"
    with TemporaryDirectory(ignore_cleanup_errors=True,dir=root) as tmp:
        here=Path(tmp)
        with zipfile.ZipFile(root/PACKS[0][0]) as files:
            for item in files.infolist():
                name=Path(item.filename).name
                if name!=executable and not (name.endswith(".dll") or name.startswith("lib") and ".so" in name):
                    continue
                require(name.isascii() and ":" not in name and name not in (".",".."),"실행기 경로 오류")
                path=here/name
                with path.open("xb") as out,files.open(item) as f:shutil.copyfileobj(f,out)
                path.chmod(0o700)
        # Pin the model by file identity. Pass only an ASCII relative name to
        # the native loader, even when the Windows profile uses Hangul.
        os.link(root/PACKS[1][0],here/"4b.gguf")
        env=dict(HOME=tmp,TMP=tmp,TEMP=tmp,LD_LIBRARY_PATH=tmp,LANG="C.UTF-8",PATH="/usr/bin:/bin")
        if WIN:
            base=os.environ["SystemRoot"]
            env.update(SystemRoot=base,WINDIR=base,PATH=str(Path(base)/"System32"),USERPROFILE=tmp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        key=secrets.token_hex(32)
        notify("로컬 4B를 메모리에 올리는 중")
        cmd=[str(here/executable),"-m","4b.gguf","--host","127.0.0.1",
             "--port",str(port),"--api-key",key,"-t",str(max(1,min(4,(os.cpu_count() or 2)//2))),
             "-ngl","0","-c","4096","-np","1"]
        # The child never inherits the frozen Python runtime's DLL path.
        with (here/"diagnostics").open("wb") as log:
            freeze=WIN and getattr(sys,"frozen",False)
            if freeze:
                import ctypes
                ctypes.windll.kernel32.SetDllDirectoryW(None)
            try:
                child=subprocess.Popen(cmd,cwd=tmp,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                    env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            finally:
                if freeze:ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
            try:
                start=time.monotonic()
                while time.monotonic()-start<100:
                    if child.poll() is not None:
                        logs=(here/"diagnostics").read_bytes()[-1800:].decode("utf-8","replace").lower()
                        hints=[s for s in ("failed to open","not found","failed to load","cannot allocate","unable to bind","invalid argument","out of memory","bad_alloc","no such file","access is denied","error loading","avx","cuda") if s in logs]
                        raise ModelError("server boot "+str(child.returncode)+" "+",".join(hints))
                    c=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
                    try:
                        c.request("GET","/health",headers={"Authorization":"Bearer "+key})
                        r=c.getresponse()
                        if r.status==200 and json.loads(r.read(4096)).get("status")=="ok":
                            break
                    except (OSError,ValueError,http.client.HTTPException):pass
                    finally:c.close()
                    time.sleep(.3)
                else:raise ModelError("server timeout")
                from .desk_engine import Local
                notify("4B 모델이 요청을 검토하고 있습니다.")
                yield Local(port,key,child)
            finally:
                if child.poll() is None:child.terminate()
                try:child.wait(8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
