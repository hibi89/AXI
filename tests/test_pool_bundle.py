import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class PoolBundle(unittest.TestCase):
    def test_pool_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-7cdffd2.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "623393bd0c506e26ceb4582ecf66edb555835de79f51742ec29320f50076eeb9")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            def submit(spec):
                return cli("task", "submit", "--spec", spec)["run_id"]
            root = Path(tmp)
            task = json.loads((root/"fixtures/cart.json").read_bytes())
            task["objective"] = task["requirements"][0]["text"] = "Sort prices in ascending order"
            task["case"] = {"prices": [3, 1]}
            checks = [[{"prices": [i, 0]}, [0, i]] for i in (1, 2, 3)]
            for name, item in (("source", task), ("program", {"expression": "sorted(prices)"}),
                               ("checks", checks)):
                (root / (name+".json")).write_text(json.dumps(item), encoding="utf8")
            src = submit("source.json")
            cli("run", src, "--program", "program.json")
            node = cli("experience", "extract", src)["node"]
            cli("experience", "verify", node, "1", "--checks", "checks.json")
            cli("experience", "promote", node, "1", "--reason", "test")
            task["family"] = "backend.pipeline"
            task["evaluator_version"] = task["requirements"][0]["acceptance_ref"] = "pipeline.v1"
            data = list(range(1400, 1000, -1))
            task["case"] = dict(inputs=dict(prices=data),
                                steps=dict(finish=dict(node=node, args=dict(prices="input.prices"))))
            (root/"draft.json").write_text(json.dumps(task), encoding="utf8")
            path = cli("prepare-pipeline", "draft.json")["file"]
            runs = []
            for _ in range(3):
                run = submit(path)
                runs.append(run)
                events = cli("run", run, "--auto")["events"]
                self.assertEqual(events[-1]["state"], "COMPLETED")
                obj = root/".axi/objects"/events[-1]["detail"]["artifact"]
                self.assertEqual(json.loads(obj.read_bytes()), {"value": sorted(data)})
            page = cli("queue", "--limit", "2")
            self.assertEqual([x["run_id"] for x in page["items"]], runs[:0:-1])
            tail = cli("queue", "--before", str(page["next_before"]), "--snapshot", str(page["snapshot"]))
            self.assertEqual([x["run_id"] for x in tail["items"]], [runs[0],src])
            result = cli("audit")
            sizes = result["pipeline_storage"]
            self.assertEqual((sizes["references"], sizes["shared_objects"]), (3, 1))
            self.assertEqual(sizes["logical_bytes"], 6003)
            self.assertLess(sizes["stored_bytes"], sizes["logical_bytes"])
            print("POOL_ARCHIVE", json.dumps(sizes), flush=True)
