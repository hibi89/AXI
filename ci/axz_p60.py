"""Check public CPU dependency metadata only. Transmit no task data or credentials."""
import json
from pathlib import Path
import shutil
import sys
import os
import urllib.request


def metadata(url):
    request = urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"axi-public-ci"})
    with urllib.request.urlopen(request,timeout=20) as reply:
        assert reply.status==200
        return json.loads(reply.read(2<<20))


def run():
    result = dict(method=sys.platform,tested=1,missed=0,local_ollama=bool(shutil.which("ollama")),
                  cpu=os.cpu_count(),free_mb=shutil.disk_usage(Path.cwd()).free>>20)
    if sys.platform=="linux":
        try:
            repo = metadata("https://huggingface.co/api/models/Qwen/Qwen3-0.6B-GGUF?blobs=true")
            file = next(item for item in repo["siblings"] if item["rfilename"]=="Qwen3-0.6B-Q8_0.gguf")
            result.update(revision=repo["sha"],license=repo["cardData"]["license"],weights=file["lfs"],
                          gated=repo["gated"])
        except (OSError,KeyError,StopIteration,ValueError) as exc:
            result["weight_status"]=type(exc).__name__
        try:
            release = metadata("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b6500")
            result["runtime"] = [[a["name"],a.get("digest"),a["size"]] for a in release["assets"]
                                 if "ubuntu" in a["name"] and "x64" in a["name"]]
        except (OSError,KeyError,ValueError) as exc:
            result["binary_status"]=type(exc).__name__
    print("LAB_RESULT "+json.dumps(result,sort_keys=True))
