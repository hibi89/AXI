"""Public runtime preflight. No credentials or personal paths in the output."""
import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path
from axz_p64 import emit


def run():
    root = Path(__file__).resolve().parents[1]
    assert sys.version_info[:2]==(3,11)
    assert os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted"
    emit(method="runtime",tested=1,missed=0,os=sys.platform,python=platform.python_version(),
         cpu=os.cpu_count(),arch=platform.machine(),sqlite=sqlite3.sqlite_version,
         runner=os.environ.get("RUNNER_ENVIRONMENT"),free_mb=shutil.disk_usage(root).free>>20,
         gpu_tool=bool(shutil.which("nvidia-smi")),local_model_server=bool(shutil.which("ollama")),
         previous_kit=(root/"reports/52731637713/axi-review.pyz").is_file())
