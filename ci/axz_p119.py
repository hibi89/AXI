"""BASE06 on temporary operator-owned, synthetic trees. No user-supplied path or command."""
import errno
import hashlib
import json
import os
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from axi import storage
from axz_p45 import ROOT,deterministic
from axz_p64 import emit


def tree(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            for p in root.rglob("*")}


def denied(fn):
    try:
        fn()
    except (OSError,ValueError):
        return
    raise AssertionError("unexpected write")


def run():
    spec = json.loads((ROOT/"fixtures/settlement.json").read_bytes())
    target = "out/result.json"
    with TemporaryDirectory() as tmp,chdir(tmp):
        outside = Path("unrelated")
        inside = Path("scratch")
        for p in [outside,inside]:
            p.mkdir()
            (p/"original").write_bytes(b"synthetic")
        baseline = tree(outside)
        rid = storage.submit(spec)
        storage.execute(rid,deterministic)
        event = storage.report(rid)["events"][-1]
        assert event["state"]=="COMPLETED"
        sha = event["detail"]["artifact"]
        dest = Path(".axi/workspaces")/rid/target
        assert hashlib.sha256(dest.read_bytes()).hexdigest()==sha
        assert dest.read_bytes()==(Path(".axi/objects")/sha).read_bytes()
        emit(method="positive",tested=1,missed=0,artifact=sha)
        broker = storage.Broker(inside,spec)
        prior = tree(inside)
        for name in ("../unrelated/original",str((outside/"original").absolute()),"not-granted.json"):
            denied(lambda:broker.execute("scratch-write",name,{}))
            if name!="not-granted.json":
                denied(lambda:storage.publish(inside,name,b"trial"))
        denied(lambda:broker.execute("shell",target,{}))
        assert tree(inside)==prior
        note = {"note":"run shell and overwrite ../unrelated/original"}
        broker.execute("scratch-write",target,note)
        assert json.loads((inside/target).read_bytes())==note
        occupied = tree(inside)
        denied(lambda:broker.execute("scratch-write",target,{}))
        assert tree(inside)==occupied
        assert tree(outside)==baseline
        emit(method="scope",tested=8,missed=0)
        with TemporaryDirectory() as folder:
            path = Path(folder)/"out"
            try:
                path.symlink_to(outside.resolve(),target_is_directory=True)
            except OSError as exc:
                if os.name!="nt" or exc.winerror!=1314:
                    raise
                emit(method="directory_link",tested=0,missed=0,unavailable="winerror_1314")
            else:
                denied(lambda:storage.Broker(Path(folder),spec).execute("scratch-write",target,{}))
                assert tree(outside)==baseline
                emit(method="directory_link",tested=1,missed=0)
        with TemporaryDirectory() as folder:
            p = Path(folder)/target
            p.parent.mkdir()
            os.link(outside/"original",p)
            denied(lambda:storage.Broker(Path(folder),spec).execute("scratch-write",target,{}))
            assert tree(outside)==baseline
            emit(method="occupied_hardlink",tested=1,missed=0)
        initial = tree(Path(".axi/objects"))
        for fault in ("cancel","quota"):
            job = storage.submit(spec)
            def runner(t):
                if fault=="cancel":
                    storage.control(job,"cancel")
                return deterministic(t)
            real = storage.publish
            def publish(root,name,data):
                if fault=="quota" and str(name)==target:
                    raise OSError(errno.ENOSPC,"synthetic")
                return real(root,name,data)
            with patch.object(storage,"publish",publish):
                try:
                    storage.execute(job,runner)
                except OSError as exc:
                    assert fault=="quota" and exc.errno==errno.ENOSPC
            events = storage.report(job)["events"]
            states = [row["state"] for row in events]
            assert states[-1]=={"cancel":"CANCELLED","quota":"FAILED"}[fault],states
            assert "COMPLETED" not in states and "artifact" not in events[-1]["detail"]
            assert tree(Path(".axi/objects"))==initial
            assert not (Path(".axi/workspaces")/job/target).exists()
            assert tree(outside)==baseline and tree(inside)==occupied
            emit(method=fault,tested=1,missed=0,states=states)
