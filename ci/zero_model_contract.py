"""HTTP contract fixture on a disposable hosted runner. No Ollama install or live inference."""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
NAME="axi-fixture:1"
PIN="9"*64


def load(run,name):
    source=ROOT/"reports"/str(run)/"win32.jsonl"
    return next(x for x in map(json.loads,source.read_bytes().splitlines())
                if x.get("name")==name and x["case"]=="choice")


def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,body):
        raw=json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        assert self.path=="/api/tags"
        self.server.lookups+=1
        item=dict(name=NAME,digest=PIN,size=1024,details=dict(format="gguf",quantization_level="Q4_K_M"))
        self.send(dict(models=[item]))

    def do_POST(self):
        assert self.path=="/api/generate"
        n=int(self.headers["Content-Length"])
        assert 0<n<65536
        body=json.loads(self.rfile.read(n))
        assert not body["stream"] and body["format"]=="json" and body["model"]==NAME
        self.server.received.append(body["prompt"])
        reply=self.server.answers.pop(0)
        self.send(dict(model=NAME,done=True,response=json.dumps(reply)))


def prompt_sha(text):
    wrapped="<|im_start|>user\n"+text+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    return digest(wrapped)


def main():
    assert __debug__
    if os.environ.get("RUNNER_ENVIRONMENT")!="github-hosted" or os.environ.get("GITHUB_ACTIONS")!="true":
        raise SystemExit("hosted runner required for local port fixture")
    demo=load(53140906477,"roster")
    direct=load(53136089418,"boxes")
    with TemporaryDirectory() as temp,HTTPServer(("127.0.0.1",11434),Fixture) as endpoint:
        root=Path(temp)
        app=root/"AX-ZERO.pyz"
        with ZipFile(ROOT/"zero-dist"/"AX-ZERO.zip") as z:
            app.write_bytes(z.read(app.name))
        endpoint.received=[]
        endpoint.lookups=0
        endpoint.answers=[dict(expression=f) for f in demo["forms"]]+[dict(value=direct["direct"])]
        task=Thread(target=endpoint.serve_forever,daemon=True)
        task.start()
        try:
            def cli(q,*args,rc=0):
                p=subprocess.run([sys.executable,"-I","-B","-X","utf8",str(app),"--json",*args],
                       input=q,cwd=temp,encoding="utf8",capture_output=True,timeout=25)
                assert p.returncode==rc,(p.returncode,p.stderr[:220])
                return json.loads(p.stdout)
            key=NAME+"@sha256:"+PIN
            assert cli("수량 미정","--challenge-model",key,rc=3)["status"]=="HOLD"
            assert not endpoint.lookups
            batch=cli(demo["q"],"--challenge-model",key,"--vary","5","--vary","7")
            assert batch["audit"]["challenges"]==["received"]*3
            assert batch["lab"]["model_candidates"]==demo["forms"]
            assert batch["lab"]["shared"]==demo["shared"]
            assert [r["value"] for r in batch["variations"]]==[2,2]
            assert [prompt_sha(s) for s in endpoint.received]==[c["prompt"] for c in demo["proposals"]]
            assert [digest(dict(expression=f)) for f in demo["forms"]]==[c["output"] for c in demo["proposals"]]
            one=cli(direct["question"],"--model",key)
            assert one["audit"]["model"]=="received" and one["value"]==direct["example_value"]
            assert one["audit"]["checks"][0]["proposed"]==direct["direct"]
            assert prompt_sha(endpoint.received[-1])==direct["direct_call"]["prompt"]
            assert not endpoint.answers and endpoint.lookups==8
            mismatch=cli(direct["question"],"--model",NAME+"@sha256:"+"8"*64)
            assert mismatch["audit"]["model"]=="unavailable" and mismatch["value"]==one["value"]
            assert endpoint.lookups==9 and len(endpoint.received)==4
            print("R001 "+json.dumps(dict(case="loopback",os=sys.platform,prompt_matches=4,answered=4,
                invalid_input_calls=0,wrong_pin_calls=0,stored_4b=True,live_ollama=False,
                witness=batch["lab"]["shared"],pyz_sha=sha256(app.read_bytes()).hexdigest())))
        finally:
            endpoint.shutdown()
            task.join(5)


if __name__=="__main__":
    main()
