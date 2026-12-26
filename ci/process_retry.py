"""Cross-process requeue test against a single pinned archive and separate synthetic ledgers."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT/"packaging"/"AXI-1588002.zip"
EXPECTED = "446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88"


def client():
    def offline(event, args):
        if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
            os._exit(98)
    sys.addaudithook(offline)
    from axi.storage import retry_held
    print("ready",flush=True)
    home = Path.cwd()
    for line in sys.stdin:
        folder,source,approval = json.loads(line)
        os.chdir(folder)
        out = []
        for _ in range(2):
            try:
                item = retry_held(source,approve=approval)
                out.append([item["status"],item.get("run_id"),item.get("reason")])
            except Exception as exc:
                label = str(exc) if str(exc) in ("unsafe database","invalid retry ledger","database is locked") else None
                out.append(["ERROR",None,[type(exc).__name__,label,getattr(exc,"winerror",None)]])
        os.chdir(home)
        print(json.dumps(out),flush=True)


def trial(n,channels):
    from axi import audit,storage
    from axi.__main__ import automatic
    from test_retry_held import RetryHeld
    t = RetryHeld("test_serialized")
    t.setUp()
    try:
        t.activate()
        approval = storage.retry_held(t.original)["evidence"]
        command = json.dumps([str(Path.cwd()),t.original,approval])+"\n"
        started = time.monotonic_ns()
        for proc in channels:
            proc.stdin.write(command)
            proc.stdin.flush()
        responses = []
        for proc in channels:
            responses.extend(json.loads(proc.stdout.readline()))
        ns = time.monotonic_ns()-started
        statuses = [row[0] for row in responses]
        children = {row[1] for row in responses if row[1]}
        clean = storage.report(t.original)==t.prior
        integrity = audit.inspect_store()["status"]
        ok = len(children)==1 and statuses.count("QUEUED")==1 and statuses.count("EXISTING")==7
        run = "skipped"
        if len(children)==1:
            result = automatic(next(iter(children)))["events"]
            run = result[-1]["state"]
            ok = ok and run=="COMPLETED" and result[-2]["detail"]["model_calls"]==0
        print("PROCESS_TRIAL",json.dumps(dict(index=n,ns=ns,ok=ok and clean and integrity=="CLEAN",
             queued=statuses.count("QUEUED"),existing=statuses.count("EXISTING"),children=len(children),
             errors=[row[2] for row in responses if row[0] not in ("QUEUED","EXISTING")],
             original=clean,integrity=integrity,execution=run)),flush=True)
    finally:
        t.doCleanups()


def controller(target):
    channels = []
    try:
        for _ in range(4):
            channels.append(subprocess.Popen([sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),
                                             str(target)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                             text=True,encoding="utf8"))
        for proc in channels:
            assert proc.stdout.readline().strip()=="ready"
        for n in range(30):
            trial(n,channels)
    finally:
        for proc in channels:
            proc.stdin.close()
        for proc in channels:
            assert proc.wait(timeout=30)==0


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)>1:
        sys.path.insert(0,sys.argv[1])
        client()
    else:
        assert hashlib.sha256(BUNDLE.read_bytes()).hexdigest()==EXPECTED
        with TemporaryDirectory() as temp:
            with zipfile.ZipFile(BUNDLE) as z:
                target = Path(z.extract("axi.pyz",temp)).resolve()
            sys.path[:0] = [str(target),str(ROOT/"tests")]
            from axi import storage
            assert str(storage.__file__).startswith(str(target))
            controller(target)
