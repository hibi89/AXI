import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class PackagedChange(unittest.TestCase):
    def test_change_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root/"원장 검사"
            archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-bd40bb7.zip"
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "1da90cc54e4bb6a77c65d4ea27738600f1716459c508b4b9ff6b98b4d23f730b")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(original)

            harness = DRIVER.split("runpy.run_path")[0] + """
sys.path.insert(0, os.path.abspath("axi.pyz"))
from pathlib import Path
from argparse import Namespace
from axi import node, registry, storage, transform, graph
from axi.backend import solve_settlement
import json

def fixture(label):
    return json.loads(Path("fixtures",label+".json").read_bytes())

def run(label):
    task = fixture(label)
    seed = storage.submit(task)
    supplied = fixture("cart-expression") if label == "cart" else None
    solve = (lambda t: transform.run(t, supplied=supplied)) if supplied else solve_settlement
    expected = storage.execute(seed, solve)["events"][-1]["detail"]["artifact"]
    key = registry.extract(seed)["node"]
    registry.verify(key,1,fixture("cart-validation") if supplied else None)
    registry.change(key,1,"promote","synthetic")
    path = Path(node.write_package(key)["file"])
    assert node.preflight(path)["status"]=="MATCH"
    def issue():
        return Namespace(op="run", file=path, run_id=storage.submit(task))

    registry.extract(seed)
    registry.verify(key,2,fixture("cart-validation") if supplied else None)
    def swap():
        registry.change(key,2,"promote","temporary")
        registry.change(key,1,"rollback","back")
    obj, method = (transform,"run") if supplied else (graph,"run_graph")
    real = getattr(obj,method)
    def change(*a, **kw):
        value = real(*a,**kw)
        swap()
        return value
    args = issue()
    setattr(obj,method,change)
    try:
        node.operate(args)
    except storage.PackageHold as exc:
        assert str(exc) == "node_activation_changed"
    else:
        raise AssertionError("approval changed during calculation")
    finally:
        setattr(obj,method,real)
    last = storage.report(args.run_id)["events"][-1]
    assert last["state"]=="HOLD" and "artifact" not in last["detail"]
    assert not (Path(".axi/workspaces")/args.run_id/task["output_schema"]["path"]).exists()
    assert node.preflight(path)["status"]=="MATCH"
    if not supplied:
        # Exit with a real partial graph. Earlier approval must not provide a cache hit.
        pending = issue()
        Path("resume.json").write_text(json.dumps([str(path),pending.run_id,key,expected]),encoding="utf8")
        original = graph.operate
        def interrupt(op,*a):
            if op=="COUNT":
                os._exit(61)
            return original(op,*a)
        graph.operate = interrupt
        node.operate(pending)
        raise AssertionError("COUNT not reached")
    fresh = node.operate(issue())["events"]
    assert fresh[-1]["detail"]["artifact"]==expected and fresh[-2]["detail"]["model_calls"]==0
    print(json.dumps(dict(state=last["state"],fresh=fresh[-1]["state"])),flush=True)
run("cart")
run("settlement")
"""
            def invoke(driver, *args, code=0):
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",driver,*args],
                                      cwd=original,timeout=60,capture_output=True)
                self.assertEqual(proc.returncode,code,proc.stderr[-400:])
                if proc.stdout:
                    return json.loads(proc.stdout)
            cart = invoke(harness, code=61)
            self.assertEqual(cart, {"state":"HOLD","fresh":"COMPLETED"})
            path, pending, key, expected = json.loads((original/"resume.json").read_bytes())
            def cli(*args,code=0):
                return invoke(DRIVER,*args,code=code)
            self.assertEqual(cli("report","--run",pending)["events"][-1]["state"],"RUNNING")
            cli("experience","rollback",key,"2","--reason","changed")
            cli("experience","rollback",key,"1","--reason","restored")
            held = cli("node","run",path,pending,"--resume",code=3)
            self.assertEqual(held,{"status":"HOLD","reason":"node_activation_changed"})
            end = cli("report","--run",pending)["events"][-1]
            self.assertEqual(end["state"],"HOLD")
            self.assertEqual(end["detail"]["model_calls"],0)
            self.assertNotIn("artifact",end["detail"])
            counts = []
            for _ in range(2):
                run = cli("task","submit","--spec","fixtures/settlement.json")["run_id"]
                rows = cli("node","run",path,run)["events"]
                self.assertEqual(rows[-1]["detail"]["artifact"], expected)
                self.assertEqual(rows[-2]["detail"]["model_calls"],0)
                steps = rows[-2]["detail"]["steps"]
                self.assertFalse(any(s["restored"] for s in steps))
                counts.append(sum(bool(s["reused_run"]) for s in steps))
            self.assertEqual(counts,[0,5])
            print("CHANGE_ZIP",json.dumps(dict(cart=cart, settlement="HOLD", exit=61, reused=counts,
                                               reason=held["reason"])),flush=True)
