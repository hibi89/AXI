import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class PipelineBundle(unittest.TestCase):
    def test_pipeline_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-67d19b5.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "4eab36295fe5271677c990cf2a6a5776c214977c8f7fc431a7e935e5d8b054db")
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
            src = submit("fixtures/cart.json")
            cli("run", src, "--program", "fixtures/cart-expression.json")
            draft = cli("experience", "extract", src)
            node, version = draft["node"], str(draft["version"])
            cli("experience", "verify", node, version, "--checks", "fixtures/cart-validation.json")
            cli("experience", "promote", node, version, "--reason", "synthetic-cart")
            root = Path(tmp)
            task = json.loads((root / "fixtures/cart.json").read_bytes())
            task["family"] = "backend.pipeline"
            task["objective"] = task["requirements"][0]["text"] = "Apply net credit to goods"
            task["evaluator_version"] = task["requirements"][0]["acceptance_ref"] = "pipeline.v1"
            task["case"] = dict(inputs=dict(amounts=[10,20], credits=[5,4], discount=1), steps={
                "credit": dict(node=node, args=dict(prices="input.credits", discount="input.discount")),
                "finish": dict(node=node, args=dict(prices="input.amounts", discount="step.credit"))})
            (root/"draft.json").write_text(json.dumps(task), encoding="utf8")
            path = cli("prepare-pipeline", "draft.json")["file"]
            for i in range(2):
                run = submit(path)
                events = cli("run", run, *(["--auto"] if i else []))["events"]
                self.assertEqual(events[-1]["state"], "COMPLETED")
                info = events[-2]["detail"]
                self.assertEqual(info["route"], "PIPELINE")
                self.assertEqual([bool(s["reused_run"]) for s in info["steps"]], [bool(i)]*2)
                obj = root / ".axi/objects" / events[-1]["detail"]["artifact"]
                self.assertEqual(json.loads(obj.read_bytes()), {"value": 22})
            if os.name == "nt":
                snippet = """$Task = Get-Content fixtures/cart.json -Raw | ConvertFrom-Json
$Task.family = 'backend.pipeline'
$Task.evaluator_version = 'pipeline.v1'
$Task.requirements[0].acceptance_ref = 'pipeline.v1'
$Task.objective = 'Apply net credit to goods'
$Task.requirements[0].text = $Task.objective
$Task.case = @{
  inputs = @{ amounts = @(10,20); credits = @(5,4); discount = 1 }
  steps = @{
    credit = @{ node = $Draft.node; args = @{ prices = 'input.credits'; discount = 'input.discount' } }
    finish = @{ node = $Draft.node; args = @{ prices = 'input.amounts'; discount = 'step.credit' } }
  }
}
$Task | ConvertTo-Json -Depth 12 | Out-File pipeline.json -Encoding utf8 -NoClobber
$Pinned = python -I axi.pyz prepare-pipeline pipeline.json | ConvertFrom-Json
$Pinned.steps
$Run = python -I axi.pyz task submit --spec $Pinned.file | ConvertFrom-Json
python -I axi.pyz run $Run.run_id --auto
"""
                self.assertIn(snippet, (root/"OFFLINE.md").read_text(encoding="utf8"))
                script = "$ErrorActionPreference='Stop'\n$Draft=@{node='" + node + "'}\n" + snippet
                script += "if ($LASTEXITCODE -ne 0) {exit 1}\n"
                proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                                      cwd=tmp, timeout=60, capture_output=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(json.loads((root/"pipeline.json").read_bytes()), task)
                self.assertIn(b'COMPLETED', proc.stdout)
                print("PIPELINE_POWERSHELL verified", flush=True)
