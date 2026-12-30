"""Pinned Windows and Linux CLI, CPU only, disposable Korean path."""
import os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
import json
import zipfile
import subprocess
from tempfile import TemporaryDirectory
from axz_p61 import WEIGHTS,BINARY,fetch
from axz_p64 import emit,digest
from axz_p85 import provision,block,cli
WIN = sys.platform=="win32"
BIN = ("https://github.com/ggml-org/llama.cpp/releases/download/b6500/llama-b6500-bin-win-cpu-x64.zip",
       13992302,"73e00267e852e666a6fce2c3fb7a2603dd1934a37259f3f45c2c1b6983fa605a") if WIN else BINARY
EXE = "llama-cli.exe" if WIN else "llama-cli"


def setup(home):
    tmp = str(home)
    if not WIN:
        provision(home)
        return dict(HOME=tmp,LD_LIBRARY_PATH=tmp,PATH="/usr/bin:/bin",LANG="C.UTF-8")
    fetch(BIN,home/"release.zip")
    with zipfile.ZipFile(home/"release.zip") as z:
        for item in z.infolist():
            name = Path(item.filename).name
            if name==EXE or name.endswith(".dll"):
                assert name.isascii() and ":" not in name
                with (home/name).open("xb") as out:
                    out.write(z.read(item))
    assert (home/EXE).is_file()
    fetch(WEIGHTS,home/"model.gguf")
    system = os.environ["SystemRoot"]
    return dict(SystemRoot=system,WINDIR=system,PATH=str(Path(system)/"System32"),
                TEMP=tmp,TMP=tmp,USERPROFILE=tmp)


def launch(script,timeout=240):
    assert sys.platform in ("linux","win32")
    with TemporaryDirectory() as tmp:
        home = Path(tmp)/"휴대 실험"
        home.mkdir()
        env = setup(home)
        child = subprocess.run([sys.executable,"-I","-B",str(Path(script).resolve()),"child"],
                    cwd=home,env=env,capture_output=True,timeout=timeout)
        if child.returncode:
            print(child.stderr[-1300:].decode(errors="replace"))
            raise RuntimeError("CPU experiment failed")
        for row in child.stdout.decode("utf-8").splitlines():
            assert row.startswith("LAB_RESULT ")
            print(row,flush=True)


def guard():
    if not WIN:
        block()
    emit(method="environment",tested=0,missed=0,os=sys.platform,cpu_only=True,binary=BIN[2],
         weights=WEIGHTS[2],socket_deny="NOT_RUN" if WIN else "PASS")


def run():
    launch(__file__)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    guard()
    rows = []
    for msg in ("2+3=? Reply only with the number.","2와 3을 더한 결과를 숫자만 적어 줘."):
        prompt = ("<|im_start|>user\n"+msg+" /no_think<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n")
        output,ms = cli(prompt,16)
        clean = output.removesuffix("[end of text]").strip()
        rows.append([clean=="5",len(clean),digest(clean),ms])
    emit(method="cli",tested=2,missed=sum(not x[0] for x in rows),rows=rows)
