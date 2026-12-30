"""UTF-8 prompt transport for pinned llama.cpp b6500 CLI. Public research inputs only."""
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def prompt_args(text,root):
    if type(text) is not str or not text or "\0" in text or "\r" in text:
        raise ValueError("expected non-empty LF text")
    raw = text.encode("utf-8")
    if len(raw)>65536:
        raise ValueError("prompt too large")
    with TemporaryDirectory(dir=root,prefix="axi-") as private:
        path = Path(private)/"prompt.txt"
        # b6500 -f removes a single terminal LF. The additional byte is framing.
        with path.open("xb") as f:
            f.write(raw+b"\n")
        yield ["--no-escape","-f",str(path.relative_to(root))]
