"""Resolve a pinned Windows CPU artifact name and digest; do not run anything yet."""
from axz_p60 import metadata
from axz_p64 import emit
import sys


def run():
    release = metadata("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b6500")
    rows = [[a["name"],a.get("digest"),a["size"]] for a in release["assets"]
            if "win" in a["name"] and "x64" in a["name"] and
            any(k in a["name"] for k in ("cpu","avx"))]
    emit(method=sys.platform,tested=1,missed=int(not rows),assets=rows)
