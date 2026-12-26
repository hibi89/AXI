"""Replicate a failed review through explicit human action, with no implicit authority."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT, unpack


SETUP = """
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

from unittest.mock import patch
from axi.task import digest
saved = json.loads(raw)
fresh = [pair([6,8],3,11),pair([3],20,0),pair([60,50],4,106)]
shifted = [pair([9,8],4,13),pair([1],10,0),pair([90,80],3,100)]
checks = Path("checks.json").resolve()
checks.write_text(json.dumps(shifted),encoding="utf8")
peer, other = Path("peer"),Path("other")
for folder in (peer, other):
    folder.mkdir()
    with chdir(folder):
        storage.snapshot_check(src,snap["evidence"],snap["authority"],restore=True)

desktop = sys.argv[2] == "desktop"
if desktop:
    from axi import ui
    errors = []
    root = ui.tk.Tk()
    root.report_callback_exception = lambda kind, exc, trace: errors.append(kind.__name__)
    desk = ui.Desk(root)
    root.update()
with chdir(peer):
    failed = transform.revalidate(key,1,saved,shifted)
    assert failed["state"] == "quarantined" and failed["passed"] == 2
    if desktop:
        manager = ui.ExperienceManager(desk)
        with patch.object(ui.messagebox,"showinfo") as info:
            manager.buttons["notice_out"].invoke()
        notice_path = Path(info.call_args.args[1]).resolve()
        manager.win.destroy()
    else:
        notice_path = Path(transform.export_notice(key,1)["file"]).resolve()
    notice = json.loads(notice_path.read_bytes())
    assert set(notice) == {"format","node","version","body","original","suite","conflicts"}
    assert notice["node"] == key and notice["version"] == 1
    assert notice["format"] == "axi-recheck-notice.v1"
    assert notice["body"] == ref[2] and notice["original"] == digest(saved)
    assert notice["suite"] == digest(shifted) and notice["conflicts"] == digest(failed["regressions"])
    assert node.preflight(path)["status"] == "HOLD"
assert node.preflight(path)["status"] == "MATCH"
def review(note=notice, baseline=saved, extra=shifted, token=None):
    return transform.apply_notice(key,1,note,baseline,extra,approve=token)
def blocked(token):
    try:
        review(token=token)
    except (ValueError,PermissionError):
        return
    raise AssertionError("stale approval")
with storage.ledger() as db:
    before = db.execute("SELECT COUNT(*) FROM changes").fetchone()
for bad in (dict(notice,version=2),dict(notice,version=True),dict(notice,body="0"*64),
            dict(notice,conflicts="0"*64),dict(notice,execute="anything")):
    assert review(bad)["status"] == "HOLD"
assert review(baseline=saved[::-1])["status"] == "HOLD"
assert review(extra=fresh)["status"] == "HOLD"
assert review(dict(notice,suite=digest(fresh)),extra=fresh)["status"] == "HOLD"
assert review(dict(notice,suite=digest(examples)),extra=examples)["status"] == "HOLD"
preview = review()
assert preview["status"] == "MISMATCH" and preview["failed_rows"] == [3]
with storage.ledger() as db:
    assert db.execute("SELECT COUNT(*) FROM changes").fetchone() == before
with chdir(other):
    blocked(preview["evidence"])
    assert node.preflight(path)["status"] == "MATCH"
transform.revalidate(key,1,saved,fresh)
blocked(preview["evidence"])
assert node.preflight(path)["status"] == "MATCH"
if desktop:
    manager = ui.ExperienceManager(desk)
    def respond(value):
        with patch.object(ui.filedialog,"askopenfilename",side_effect=[str(notice_path),str(original),str(checks)]),              patch.object(ui.messagebox,"askyesno",side_effect=value) as ask:
            manager.buttons["notice_in"].invoke()
            assert ask.call_args.kwargs["default"] == "no" and not errors
    respond(lambda *a,**kw: False)
    assert node.preflight(path)["status"] == "MATCH"
    def replace(*a,**kw):
        checks.write_text(json.dumps(fresh),encoding="utf8")
        return True
    respond(replace)
    assert node.preflight(path)["status"] == "MATCH"
    checks.write_text(json.dumps(shifted),encoding="utf8")
    respond(lambda *a,**kw: True)
    assert manager.item["status"] == "quarantined" and node.preflight(path)["status"] == "HOLD"
    desk.worker.shutdown()
    root.destroy()
print(json.dumps(dict(node=key,path=str(path),original=str(original),notice=str(notice_path),
                      checks=str(checks),fingerprint=digest(notice))))
"""

RUN = """
import os,sys,runpy
def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)
sys.addaudithook(offline)
sys.path.insert(0,sys.argv.pop(1))
runpy.run_module("axi",run_name="__main__")
"""

VERIFY = """
from axi import node,registry,transform
from pathlib import Path
key,path = sys.argv[1:]
assert node.preflight(Path(path))["status"] == "HOLD"
with registry.registry() as db:
    assert len(transform.regressions(db,key)) == 1
    assert registry.state(db,key,1) == "quarantined"
"""


def exercise(test, archive=None, desktop=False):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)/"사본 대조"
        if archive:
            target = unpack(test, root, *archive)
        else:
            target = ROOT/"src"
            (root/"fixtures").mkdir(parents=True)
            shutil.copyfile(ROOT/"fixtures/cart.json",root/"fixtures/cart.json")

        def run(script,*args,cwd=root,code=0):
            proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",script,str(target),*args],
                                  cwd=cwd,capture_output=True,timeout=60)
            test.assertEqual(proc.returncode,code,proc.stderr[-850:])
            return json.loads(proc.stdout) if proc.stdout else None
        info = run(SETUP,"desktop" if desktop else "cli")
        if not desktop:
            exported = run(RUN,"experience","export-notice",info["node"],"1",cwd=root/"peer")
            test.assertEqual(exported["sha256"],info["fingerprint"])
            args = ["experience","review-notice",info["node"],"1","--notice",info["notice"],
                    "--original",info["original"],"--checks",info["checks"]]
            receipt = run(RUN,*args,code=3)
            test.assertEqual(receipt["failed_rows"],[3])
            test.assertNotIn("prices",json.dumps(receipt))
            apply = args+["--approve",receipt["evidence"]]
            test.assertEqual(run(RUN,*apply)["status"],"QUARANTINED")
            run(RUN,*apply,code=2)
        run(RUN.split("runpy.run_module")[0]+VERIFY,info["node"],info["path"])
        print("NOTICE_REVIEW",json.dumps(dict(archive=bool(archive),desktop=desktop,
              failed_rows=[3],conflicts=1,source="HOLD",peer="HOLD",other="MATCH")),flush=True)


class Review(unittest.TestCase):
    def test_notice_cli(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_notice_desktop(self):
        exercise(self,desktop=True)

    def test_notice_cli_bundle(self):
        exercise(self, ("AXI-daffce3.zip","2acf86985eb48f37f3d03db63c16941579d4fba3c19ff2a7e4a4879bfce3bf3d"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_notice_desktop_bundle(self):
        exercise(self, ("AXI-daffce3.zip","2acf86985eb48f37f3d03db63c16941579d4fba3c19ff2a7e4a4879bfce3bf3d"), desktop=True)
