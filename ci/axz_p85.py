"""Start the pinned CLI without any sockets, including loopback. Only public synthetic input."""
from pathlib import Path
import sys
import json
import zipfile
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p61 import fetch,BINARY,WEIGHTS
from axz_p64 import emit,digest
from axz_p84 import block


def provision(home):
    fetch(BINARY,home/"release.zip")
    with zipfile.ZipFile(home/"release.zip") as z:
        for item in z.infolist():
            name = Path(item.filename).name
            if name=="llama-cli" or (name.startswith("lib") and ".so" in name):
                f = home/name
                with f.open("xb") as out:
                    out.write(z.read(item))
                f.chmod(0o700)
    assert (home/"llama-cli").is_file()
    fetch(WEIGHTS,home/"model.gguf")


def cli(prompt,limit=96):
    start = monotonic()
    proc = subprocess.run(["./llama-cli","-m","model.gguf","-ngl","0","-t","4","-c","1024",
                  "-n",str(limit),"--temp","0","--seed","42","--no-conversation",
                  "--no-display-prompt","-p",prompt],stdin=subprocess.DEVNULL,
                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=65)
    if proc.returncode:
        print("CLI_ERROR",proc.returncode,proc.stderr[-350:].decode(errors="replace"),file=sys.stderr)
        raise RuntimeError("cli failed")
    value = proc.stdout.decode("utf-8").strip()
    return value,round((monotonic()-start)*1000,2)


def worker():
    block()
    prompt = ("<|im_start|>user\n2+3=? Reply only with the number. /no_think<|im_end|>\n"
              "<|im_start|>assistant\n<think>\n\n</think>\n\n")
    records = []
    for i in range(2):
        value,ms = cli(prompt,4)
        clean = value.removesuffix("[end of text]").strip()
        records.append([len(value),digest(value),clean=="5",ms])
    emit(method="cold_starts",tested=2,missed=sum(not x[2] for x in records),rows=records,
         same=records[0][1]==records[1][1],binary=BINARY[2],weight=WEIGHTS[2])


def offline(path,timeout=180):
    if sys.platform!="linux":
        emit(method="windows_model_not_run",tested=0,missed=0)
        return
    with TemporaryDirectory() as tmp:
        provision(Path(tmp))
        child = subprocess.run([sys.executable,"-I","-B",str(Path(path).resolve()),"child"],
                cwd=tmp,env=dict(LANG="C.UTF-8",HOME=tmp,LD_LIBRARY_PATH=tmp,PATH="/usr/bin:/bin"),
                capture_output=True,timeout=timeout)
        if child.returncode:
            print(child.stderr[-900:].decode(errors="replace"))
            raise RuntimeError("isolated process failed")
        for row in child.stdout.decode().splitlines():
            assert row.startswith("LAB_RESULT ")
            print(row,flush=True)


def run():
    offline(__file__)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker()
