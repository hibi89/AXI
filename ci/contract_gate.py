"""Verify task integrity and run existing scope probes on the rebuilt candidate."""
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import sys
import tempfile
from contextlib import chdir
import zipfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"), str(ROOT/"tests")]
from axi import storage
from axi.__main__ import automatic
from axi.task import digest
import test_execution_scope as scope


def check(task):
    original = storage.submit(task)
    with storage.ledger() as db:
        parsed, checksum = storage.checked_spec(db,original)
        assert parsed == task and checksum == digest(task)
    for change in ("unknown","duplicate","weight","outside"):
        t = copy.deepcopy(task)
        if change == "unknown":
            t["mandatory_extra"] = 1
        elif change == "duplicate":
            t["requirements"][0]["weight"] = 50
            t["requirements"] *= 2
        elif change == "weight":
            t["requirements"][0]["weight"] = 99
        else:
            t["output_schema"]["path"] = "other.json"
        try:
            storage.submit(t)
        except ValueError:
            continue
        raise AssertionError(change)
    with storage.ledger() as db:
        assert db.execute("SELECT count(*) FROM tasks").fetchone() == (1,)
    rid = storage.submit(dict(task,approved_capabilities=[]))
    last = automatic(rid)["events"][-1]
    assert last["state"] == "HOLD" and last["detail"]["reason"] == "missing_write_grant"
    for query in ("UPDATE tasks SET hash='changed' WHERE id=?",
                  "UPDATE receipts SET detail='{}' WHERE id=?"):
        rid = storage.submit(task)
        with storage.ledger() as db:
            with db:
                try:
                    db.execute(query, (rid,))
                except sqlite3.IntegrityError as exc:
                    assert "receipts" in query and str(exc) == "immutable receipt"
                    assert storage.checked_spec(db,rid)[0] == task
                    continue
        try:
            automatic(rid)
        except ValueError:
            assert [x["state"] for x in storage.report(rid)["events"]] == ["QUEUED"]
        else:
            raise AssertionError(query)
    assert not list(Path(".axi/workspaces").rglob("*.json"))
    print("BASE_OK",checksum)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    import test_package_decision
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_package_decision)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise SystemExit(1)
    data = runpy.run_path(str(ROOT/"packaging/build.py"))["build"]()
    print("CANDIDATE",hashlib.sha256(data).hexdigest())
    with tempfile.TemporaryDirectory() as tmp:
        with chdir(tmp):
            check(json.loads((ROOT/"fixtures/settlement.json").read_bytes()))
        def unpack(case, root, *unused):
            with zipfile.ZipFile(Path(tmp)/"bundle.zip") as z:
                z.extractall(root)
            return root/"axi.pyz"
        (Path(tmp)/"bundle.zip").write_bytes(data)
        scope.unpack = unpack
        scope.exercise(unittest.TestCase(), ("candidate",), "fixed")
