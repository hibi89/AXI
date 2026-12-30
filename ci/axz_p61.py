"""Pinned Linux CPU-only dependency provision and temporary loopback inference."""
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
import urllib.request
import zipfile

REV = "23749fefcc72300e3a2ad315e1317431b06b590a"
BINARY = ("https://github.com/ggml-org/llama.cpp/releases/download/b6500/llama-b6500-bin-ubuntu-x64.zip",
          12754315,"716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2")
WEIGHTS = ("https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/"+REV+"/Qwen3-0.6B-Q8_0.gguf",
           639446688,"9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031")
PORT = 18743


def fetch(item,path):
    url,size,expected = item
    checksum = hashlib.sha256()
    with urllib.request.urlopen(url,timeout=60) as source,path.open("xb") as out:
        if source.status!=200 or not source.url.startswith("https://"):
            raise ValueError("download failed")
        while block:=source.read(1<<20):
            if out.tell()+len(block)>size:
                raise ValueError("wrong size")
            checksum.update(block)
            out.write(block)
    if path.stat().st_size!=size or checksum.hexdigest()!=expected:
        raise ValueError("dependency mismatch")


def request(route,body=None):
    con = http.client.HTTPConnection("127.0.0.1",PORT,timeout=35)
    try:
        if body is None:
            con.request("GET",route)
        else:
            con.request("POST",route,json.dumps(body).encode(),{"Content-Type":"application/json"})
        response = con.getresponse()
        data = response.read(1048576)
        if response.status!=200:
            raise RuntimeError("local HTTP "+str(response.status))
        return json.loads(data)
    finally:
        con.close()


@contextmanager
def runtime():
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        fetch(BINARY,home/"release.zip")
        with zipfile.ZipFile(home/"release.zip") as z:
            for item in z.infolist():
                name = Path(item.filename).name
                if name=="llama-server" or (name.startswith("lib") and ".so" in name):
                    f = home/name
                    with f.open("xb") as out:
                        out.write(z.read(item))
                    f.chmod(0o700)
        if not (home/"llama-server").is_file():
            raise RuntimeError("server unavailable")
        fetch(WEIGHTS,home/"model.gguf")
        started = monotonic()
        with (home/"log").open("wb") as log:
            child = subprocess.Popen([str(home/"llama-server"),"-m",str(home/"model.gguf"),
                      "--host","127.0.0.1","--port",str(PORT),"-ngl","0","-t","4","-c","1024","-np","1"],
                      env=dict(HOME=tmp,LD_LIBRARY_PATH=tmp,PATH="/usr/bin:/bin",LANG="C.UTF-8"),
                      cwd=tmp,stdout=log,stderr=log,stdin=subprocess.DEVNULL)
            try:
                while monotonic()-started<60:
                    if child.poll() is not None:
                        print("START_ERROR",(home/"log").read_text(errors="replace")[-450:])
                        raise RuntimeError("model load")
                    try:
                        status = request("/health")
                    except (OSError,RuntimeError):
                        sleep(.25)
                        continue
                    if status.get("status")=="ok":
                        break
                else:
                    raise RuntimeError("model not ready")
                yield child,round((monotonic()-started)*1000)
            finally:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


def generate(message,limit=4):
    prompt = ("<|im_start|>user\n"+message+" /no_think<|im_end|>\n"
              "<|im_start|>assistant\n<think>\n\n</think>\n\n")
    receipt = request("/completion",dict(prompt=prompt,n_predict=limit,temperature=0,
                      seed=613,cache_prompt=False,stop=["\n","<|im_end|>"]))
    if receipt.get("truncated"):
        raise ValueError("prompt truncated")
    return receipt["content"].strip(),receipt["timings"]


def run():
    if sys.platform!="linux":
        print('LAB_RESULT {"method":"windows_not_run","tested":0,"missed":0}')
        return
    with runtime() as (child,startup):
        values = []
        for question in ("2+3=? Reply only with the number.","2와 3을 더한 결과를 숫자만 적어 줘."):
            answer,times = generate(question)
            values.append(dict(correct=answer=="5",prompt=times.get("prompt_n"),
                          tokens=times.get("predicted_n"),ms=times.get("predicted_ms")))
        print("LAB_RESULT "+json.dumps(dict(method="qwen_cpu",tested=2,
              missed=sum(not x["correct"] for x in values),startup_ms=startup,
              weights=WEIGHTS[2],binary=BINARY[2],rows=values),sort_keys=True))
