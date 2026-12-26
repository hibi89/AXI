"""Restore the human check file and revalidate the exact ZIP without network or model."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import unpack


DRIVER = """
from contextlib import chdir
from pathlib import Path
import os, json, sys, shutil, hashlib


def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


sys.addaudithook(offline)
sys.path.insert(0, sys.argv[1])
from axi import transform, node, registry, storage, model
assert str(transform.__file__).startswith(sys.argv[1])
model.Ollama.generate = lambda *a, **kw: os._exit(97)
task = json.loads(Path("fixtures/cart.json").read_bytes())
def pair(x,n,y):
    return [dict(prices=x,discount=n),y]


examples = [pair([50,90],10,130),pair([3,7],14,0),pair([8,11,1],4,16)]
preview = transform.induce(task, examples)
key = transform.induce(task, examples, preview["evidence"])["node"]
ref = key,1,registry.search(key)[0]["sha256"]
challenge = transform.lesson_challenge(*ref)
check = transform.check_lesson(*ref,challenge,[0,4,0,115])
assert check["state"] == "validated"
original = Path(check["file"])
raw = original.read_bytes()
assert hashlib.sha256(raw).hexdigest() == check["suite_digest"]
registry.change(key,1,"promote","synthetic")
path = Path(node.write_package(key)["file"])
snap = storage.snapshot_create()
src = Path(snap["folder"]).resolve()
medium, restored = Path("copy"), Path("restored")
medium.mkdir()
restored.mkdir()
proof = snap["evidence"],snap["authority"]
copy = storage.snapshot_copy(src, medium, *proof)
assert copy["status"] == "COPIED"
good = (medium / copy["folder"]).resolve()
bad = (medium/"damaged").resolve()
shutil.copytree(good,bad)
(bad/"data"/original.relative_to(".axi")).write_bytes(b"[]")
with chdir(restored):
    try:
        storage.snapshot_check(bad,*proof,restore=True)
    except storage.RestoreHold as exc:
        assert str(exc) == "snapshot_contents_changed"
    else:
        raise AssertionError("damaged checks accepted")
    assert not Path(".axi").exists()
    report = storage.snapshot_check(good,*proof,restore=True)
    assert report["status"] == "BOUND" and report["authority"] != proof[1]
    assert original.read_bytes() == raw and node.preflight(path)["status"] == "MATCH"
    saved = json.loads(original.read_bytes())
    fresh = [pair([6,8],3,11),pair([3],20,0),pair([60,50],4,106)]
    for baseline, probes, reason in [(saved[::-1],fresh,"original suite mismatch"),
                                      (saved,examples,"provide unseen compatible inputs")]:
        try:
            transform.revalidate(key,1,baseline,probes)
        except ValueError as exc:
            assert str(exc) == reason
        else:
            raise AssertionError(reason)
    success = transform.revalidate(key,1,saved,fresh)
    assert success["state"] == "promoted" and success["passed"] == 3
    shifted = [pair([9,8],4,13),pair([1],10,0),pair([90,80],3,100)]
    fail = transform.revalidate(key,1,saved,shifted)
    assert fail["state"] == "quarantined" and fail["passed"] == 2
    assert node.preflight(path)["status"] == "HOLD"
assert original.read_bytes() == raw and node.preflight(path)["status"] == "MATCH"
print(json.dumps(dict(digest=check["suite_digest"], damaged="rejected", authority_changed=True,
                      initial=success["original_passed"], fresh=success["passed"], shifted=fail["passed"],
                      source="MATCH",restored="HOLD")))
"""


class LessonMove(unittest.TestCase):
    def test_recheck_after_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)/"가르치기"
            target = unpack(self,base,"AXI-59cc7a2.zip","1b914cd3401efb42000ac0fb3c3e113e8f8dcd3cb074498e6611bb15c3c1c7d9")
            proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target)],
                                  cwd=base,capture_output=True,timeout=60)
            self.assertEqual(proc.returncode,0,proc.stderr[-650:])
            print("CHECK_RESTORE",json.dumps(json.loads(proc.stdout)),flush=True)
