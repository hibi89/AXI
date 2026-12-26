import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class PackagedApproval(unittest.TestCase):
    def test_packaged_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root/"원장 검사"
            archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-a55352b.zip"
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "b47fa8930c515376811507ee3d90702978f1841e733efc8e5207f9706348ce10")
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

    assert node._lookup_package is node._single_lookup
    args = issue()
    events = node.operate(args)["events"]
    assert events[-1]["detail"]["artifact"] == expected
    assert events[-2]["detail"]["model_calls"] == 0
    obj, method = (transform,"run") if supplied else (graph,"run_graph")
    real = getattr(obj,method)
    def withdraw(*a, **kw):
        value = real(*a, **kw)
        registry.change(key,1,"revoke","during computation")
        return value
    second = issue()
    setattr(obj,method,withdraw)
    try:
        node.operate(second)
    except PermissionError:
        pass
    else:
        raise AssertionError("revoked output")
    finally:
        setattr(obj,method,real)
    last = storage.report(second.run_id)["events"][-1]
    assert last["state"]=="HOLD" and "artifact" not in last["detail"]
    assert not (Path(".axi/workspaces")/second.run_id/task["output_schema"]["path"]).exists()
    return [events[-1]["state"],last["state"]]
print(json.dumps({name:run(name) for name in ("settlement","cart")}))
"""
            result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", harness],
                                    cwd=original, timeout=60, capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr[-600:])
            rows = json.loads(result.stdout)
            self.assertEqual(rows, {k:["COMPLETED","HOLD"] for k in ("settlement","cart")})
            print("ACTIVATION_ZIP", json.dumps(rows), flush=True)
