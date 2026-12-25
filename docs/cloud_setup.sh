#!/usr/bin/env bash
# Run manually from the repo root on an approved free Linux cloud host only.
# bash docs/cloud_setup.sh --cloud
# Then use the printed activation command in this shell. No downloads.
set -euo pipefail
if [[ ${1:-} != --cloud || $(uname -s) != Linux ]]; then
  echo 'Requires a confirmed free Linux cloud workspace and --cloud.' >&2
  exit 2
fi
[[ -f docs/CLOUD_RUNBOOK.md && -f HANDOFF.md && -f AGENTS.md ]] || exit 2
case "$(git remote get-url origin)" in
  https://github.com/hibi89/AXI|https://github.com/hibi89/AXI.git|git@github.com:hibi89/AXI.git) ;;
  *) echo 'Check AXI origin before setup.' >&2; exit 2 ;;
esac
if [[ $(git branch --show-current) != dev/axi-v1 || -n $(git status --porcelain) ]]; then
  echo 'Check branch and pending changes. Nothing reset.' >&2
  exit 2
fi
head=$(git rev-parse HEAD)
echo "AXI HEAD $head"
remote=$(GIT_TERMINAL_PROMPT=0 git ls-remote --exit-code origin refs/heads/dev/axi-v1)
[[ ${remote%%[[:space:]]*} == "$head" ]] || { echo 'Remote HEAD differs.' >&2; exit 2; }
py=$(command -v python3.11 || command -v python3)
"$py" -I -c 'import sys; print(sys.version); sys.exit(int(sys.version_info < (3,11)))'
envdir=$(mktemp -d /tmp/axi-cloud.XXXXXXXX)
"$py" -I -m venv "$envdir"
"$envdir/bin/python" -I - <<'PY'
import os, shutil, sqlite3, sys, tempfile
from pathlib import Path
print("Python 3.11 target", "matched" if sys.version_info[:2] == (3, 11) else "NOT_RUN")
print("CPU affinity", len(os.sched_getaffinity(0)))
for name in ("cpu.max", "memory.max"):
    path = Path("/sys/fs/cgroup") / name
    print(name, path.read_text().strip() if path.is_file() else "unknown")
print("workspace free bytes", shutil.disk_usage(".").free)
for tool in ("ollama", "nvidia-smi"):
    print(tool, "on PATH" if shutil.which(tool) else "not on PATH")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "probe.db"
    db = sqlite3.connect(path)
    with db:
        db.execute("CREATE TABLE probe(n INTEGER)")
        db.execute("INSERT INTO probe VALUES(1)")
    db.close()
    db = sqlite3.connect(path)
    if db.execute("SELECT n FROM probe").fetchall() != [(1,)]:
        raise RuntimeError("SQLite persistence failed")
    db.close()
print("SQLite", sqlite3.sqlite_version, "reopen OK")
PY
printf 'Activate with: source %q/bin/activate\n' "$envdir"
echo 'Environment only. No AXI tests run. Next: S01 per HANDOFF.md.'
