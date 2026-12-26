"""Run the actual retry regression repeatedly, reporting only public synthetic diagnostics."""
import json
from pathlib import Path
import sqlite3
import stat
import sys
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"tests")]
import test_retry_held as suite
from axi import storage

original = Path.lstat
pool = suite.ThreadPoolExecutor
observed = []
start = time.monotonic_ns()


def watch(path):
    if path.name not in ("store.sqlite","store.sqlite-wal","store.sqlite-shm","store.sqlite-journal"):
        return original(path)
    if sys._getframe(1).f_code.co_name != "_store":
        return original(path)
    try:
        st = original(path)
    except OSError as exc:
        observed.append([path.name,threading.get_ident(),time.monotonic_ns()-start,
                         type(exc).__name__,exc.errno,getattr(exc,"winerror",None)])
        raise
    attrs = getattr(st,"st_file_attributes",0)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or attrs & 1024:
        observed.append([path.name,threading.get_ident(),time.monotonic_ns()-start,
                         "stat",st.st_nlink,attrs,stat.S_IFMT(st.st_mode)])
    return st


def run():
    assert sys.flags.optimize == 0
    assert Path(storage.__file__).resolve().is_relative_to(ROOT/"src")
    print("LEDGER_HOST",sys.platform,sys.version.split()[0],sqlite3.sqlite_version,flush=True)
    Path.lstat = watch
    failures = 0
    for workers in (1,4):
        suite.ThreadPoolExecutor = lambda max_workers: pool(max_workers=workers)
        for attempt in range(30 if workers == 1 else 90):
            observed.clear()
            started = time.monotonic_ns()
            test = suite.RetryHeld("test_serialized")
            result = unittest.TestResult()
            test.run(result)
            elapsed = time.monotonic_ns()-started
            last = [s.splitlines()[-1][:130] for _,s in result.failures+result.errors]
            ok = result.wasSuccessful() and result.testsRun == 1 and not result.skipped
            failures += int(not ok)
            print("LEDGER_TRIAL",json.dumps(dict(workers=workers,index=attempt,ok=ok,ns=elapsed,
                  failure=last,observed=observed,anomalies=len(observed))),flush=True)
    print("LEDGER_FAILURES",failures,flush=True)
    if failures and "--require-clean" in sys.argv:
        raise SystemExit(1)


if __name__=="__main__":
    run()
