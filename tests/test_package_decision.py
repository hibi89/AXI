"""Refusals are not settlement conflicts. Unrelated solver errors must stay failures."""
import copy
import json
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from axi import graph, node, registry, storage
from axi.__main__ import automatic


class PackageDecision(unittest.TestCase):
    def test_file_scope(self):
        spec = json.loads((Path(__file__).resolve().parents[1]/"fixtures/settlement.json").read_bytes())
        with TemporaryDirectory() as root, chdir(root):
            self.compare(spec)

    def compare(self, spec):
        opposite = copy.deepcopy(spec)
        opposite["case"]["identity"] = "vendor_receipt"
        files = []
        for t in (spec, opposite):
            rid = storage.submit(t)
            automatic(rid)
            key = registry.extract(rid)["node"]
            registry.verify(key, 1)
            registry.change(key, 1, "promote", "synthetic")
            files.append(Path(node.write_package(key, 1)["file"]))

        def attempt(t, path, exc=None, reason=None):
            rid = storage.submit(t)
            args = SimpleNamespace(op="run", file=path, run_id=rid)
            if exc:
                with patch.object(graph, "run_graph") as walk, self.assertRaises(exc):
                    node.operate(args)
                walk.assert_not_called()
                trace = storage.report(rid)["events"]
                state = "HOLD" if exc is storage.PackageHold else "FAILED"
                self.assertEqual([e["state"] for e in trace], ["QUEUED", "PRECHECK", state])
                self.assertEqual(trace[-1]["detail"]["reason"], reason)
                self.assertEqual(trace[-1]["detail"]["model_calls"], 0)
                self.assertNotIn("artifact", trace[-1]["detail"])
                self.assertFalse((Path(".axi/workspaces")/rid).exists())
                print("FILE_DECISION", state, reason)
            else:
                end = node.operate(args)["events"][-1]
                raw = (Path(".axi/workspaces")/rid/"out/result.json").read_bytes()
                self.assertEqual(node.sha(raw).hex(), end["detail"]["artifact"])
                return end["state"], json.loads(raw)

        file, other = files
        attempt(opposite, file, storage.PackageHold, "settlement_identity_mismatch")
        attempt(spec, other, storage.PackageHold, "settlement_identity_mismatch")
        raw = file.read_bytes()
        for bad in (raw[:5], raw[:-1]+bytes([raw[-1]^1])):
            file.write_bytes(bad)
            attempt(opposite, file, storage.PackageInvalid, "invalid_envelope")
        file.write_bytes(raw)
        side = Path(str(file)+".axi.json")
        saved = side.read_bytes()
        side.write_bytes(b"{}")
        attempt(spec, file, storage.PackageInvalid, "invalid_metadata")
        side.write_bytes(Path(str(other)+".axi.json").read_bytes())
        attempt(spec, file, storage.PackageInvalid, "envelope_mismatch")
        side.write_bytes(saved)
        self.assertEqual(attempt(spec,file), ("COMPLETED",dict(status="OK",total_cents=150,count=2)))
        conflict = copy.deepcopy(spec)
        conflict["case"]["rows"][1]["cents"] += 1
        self.assertEqual(attempt(conflict,file), ("HOLD",dict(status="HOLD",total_cents=None,count=None)))
        rid = storage.submit(spec)
        with patch.object(graph, "run_graph", side_effect=ValueError("internal")), self.assertRaises(ValueError):
            node.operate(SimpleNamespace(op="run",file=file,run_id=rid))
        self.assertEqual(storage.report(rid)["events"][-1]["state"], "FAILED")
