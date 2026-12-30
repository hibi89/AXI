"""Same hosted machine, identical model, CPython and runtime. Crossover paths and CPU threads."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
import os
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from random import Random
from axz_p89 import setup,guard,WIN,EXE,emit,digest
from axi_prompt import prompt_args
from discovery_business import fresh
from discovery_solver import message


def run():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        home = root/"work"
        home.mkdir()
        env = setup(home)
        for i,name in enumerate(("work","휴대 실험","휴대 실험","work")):
            target = root/name
            if target!=home:
                home.rename(target)
                env = {k:v.replace(str(home),str(target)) for k,v in env.items()}
                home = target
            child = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(i)],
                                   cwd=home,env=env,capture_output=True,timeout=146)
            assert child.returncode==0,child.stderr[-480:]
            for row in child.stdout.decode("utf-8").splitlines():
                assert row.startswith("LAB_RESULT ")
                print(row,flush=True)


def probe(prompt,threads):
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t",str(threads),"-tb",str(threads),
           "-c","1024","-n","96","--temp","0","--seed","42","--no-conversation","--no-display-prompt"]
    begin = monotonic()
    with prompt_args(prompt,Path.cwd()) as args:
        p = subprocess.run(cmd+args,stdin=subprocess.DEVNULL,capture_output=True,timeout=45)
    return [p.returncode,round((monotonic()-begin)*1000),len(p.stdout),
            digest(p.stdout.decode("utf-8",errors="replace").replace("\r\n","\n").strip()),
            b"eval time" in p.stderr]


if __name__=="__main__":
    guard()
    i = int(sys.argv[1])
    assert Path.cwd().name==("work" if i in (0,3) else "휴대 실험")
    all_tasks = list(fresh())
    for seed in range(3):
        Random(11710+seed).shuffle(all_tasks)
        key,t,*_ = all_tasks[0]
        prompt = message(t,"direct")[0]
        for n in ((1,4) if (i+seed)%2 else (4,1)):
            r = probe(prompt,n)
            emit(method="path"+str(i),tested=1,missed=int(r[0]!=0),key=key,threads=n,ko=i in (1,2),
                 request=digest(prompt),exit=r[0],ms=r[1],size=r[2],output=r[3],timing=r[4])
