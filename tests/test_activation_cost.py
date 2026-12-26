import json
import sqlite3
import tempfile
import unittest
from argparse import Namespace
from contextlib import chdir, ExitStack
from pathlib import Path
from time import perf_counter_ns as tick
from unittest.mock import patch

from axi import node, registry, transform, graph
from axi.backend import solve_settlement
from axi.storage import execute, submit, report, snapshot_create, snapshot_check

FIXTURES = Path(__file__).resolve().parents[1]/"fixtures"


def fixture(name):
    return json.loads((FIXTURES/(name+".json")).read_bytes())


def build(label):
    spec = fixture(label)
    source = submit(spec)
    supplied = fixture("cart-expression") if label == "cart" else None
    solve = (lambda t: transform.run(t, supplied=supplied)) if supplied else solve_settlement
    expected = execute(source, solve)["events"][-1]["detail"]["artifact"]
    probes = fixture("cart-validation") if supplied else None
    begin = tick()
    key = registry.extract(source)["node"]
    registry.verify(key, 1, probes)
    registry.change(key, 1, "promote", "synthetic")
    path = Path(node.write_package(key)["file"])
    return spec, key, expected, path, tick()-begin, source


def _verify_activation(body):
    from axi.storage import ledger
    with ledger() as db:
        db.execute("BEGIN")
        if db.execute("SELECT version FROM active WHERE node=?", (body["node"],)).fetchone() != (body["version"],):
            raise PermissionError("inactive package")
        return node._approval_history(db, body)


def _baseline_lookup(task, db):
    from axi.registry import route
    from axi.transform import lookup
    body = lookup(task) if task["family"] == "backend.transform" else route(task)
    if body is not None:
        return body, _verify_activation(body)
    return None


class ActivationCost(unittest.TestCase):
    def test_pairs(self):
        with tempfile.TemporaryDirectory() as folder, chdir(folder):
            for label in ("settlement", "cart"):
                samples = {"baseline":[], "candidate":[]}
                Path(label).mkdir()
                with chdir(label):
                    spec, key, expected, path, setup, source = build(label)
                    backup = snapshot_create()
                    snapshot = Path(backup["folder"]).resolve()
                for arm in samples:
                    Path(label+arm).mkdir()
                    with chdir(label+arm):
                        snapshot_check(snapshot, backup["evidence"], backup["authority"], restore=True)
                        self.assertEqual(node.preflight(path)["status"],"MATCH")
                for pair in range(13):
                    for arm in (list(samples) if pair%2 == 0 else list(samples)[::-1]):
                        with chdir(label+arm), ExitStack() as stack:
                            start = tick()
                            pending = submit(spec)
                            enqueue = tick()-start
                            args = Namespace(op="run", file=path, run_id=pending)
                            count = 0
                            connect = sqlite3.connect
                            def counted(*a, **kw):
                                nonlocal count
                                count += 1
                                return connect(*a, **kw)
                            stack.enter_context(patch("sqlite3.connect", counted))
                            lookup = node._single_lookup if arm=="candidate" else _baseline_lookup
                            stack.enter_context(patch("axi.node._lookup_package", lookup))
                            start = tick()
                            try:
                                events = node.operate(args)["events"]
                                elapsed = tick()-start
                                status = events[-1]["state"]
                                equal = events[-1]["detail"].get("artifact") == expected
                                calls = events[-2]["detail"].get("model_calls")
                            except Exception as exc:
                                elapsed = tick()-start
                                status = report(pending)["events"][-1]["state"] + "/" + type(exc).__name__
                                equal, calls = False, None
                            samples[arm].append([enqueue, elapsed, count, status, equal, calls])
                print("ACTIVATION_COST", json.dumps(dict(label=label, setup=setup,
                                                         samples=samples),separators=(",",":")),flush=True)
                self.assertTrue(all(r[3:] == ["COMPLETED",True,0] for rows in samples.values() for r in rows))

    def test_gates(self):
        for label in ("settlement", "cart"):
            for lookup in (_baseline_lookup, node._single_lookup):
                with self.subTest(label=label, arm=lookup.__name__), tempfile.TemporaryDirectory() as tmp, \
                        chdir(tmp), patch("axi.node._lookup_package", lookup):
                    spec, key, expected, path, _, source = build(label)

                    def attempt(exception=None):
                        pending = submit(spec)
                        args = Namespace(op="run", file=path, run_id=pending)
                        if exception is None:
                            result = node.operate(args)
                            self.assertEqual(result["events"][-1]["detail"]["artifact"], expected)
                        else:
                            with self.assertRaises(exception):
                                node.operate(args)
                            final = report(pending)["events"][-1]
                            self.assertIn(final["state"], ("FAILED","HOLD"))
                            self.assertNotIn("artifact", final["detail"])
                            self.assertFalse((Path(".axi/workspaces")/pending/spec["output_schema"]["path"]).exists())

                    meta = path.with_name(path.name+".axi.json")
                    saved = meta.read_bytes()
                    meta.write_text(json.dumps(dict(json.loads(saved),effect="other")), encoding="utf8")
                    attempt(ValueError)
                    meta.write_bytes(saved)
                    registry.extract(source)
                    registry.verify(key,2,fixture("cart-validation") if label=="cart" else None)
                    registry.change(key,2,"promote","replace")
                    attempt(ValueError)
                    registry.change(key,1,"rollback","back")
                    attempt()
                    module, method = (transform,"run") if label=="cart" else (graph,"run_graph")
                    real = getattr(module, method)
                    def revoke(*a, **kw):
                        value = real(*a, **kw)
                        registry.change(key,1,"revoke","before publication")
                        return value
                    with patch.object(module, method, revoke):
                        attempt(PermissionError)
                    attempt(PermissionError)
                    registry.change(key,2,"rollback","other")
                    second = Path(node.write_package(key)["file"])
                    with registry.registry() as db:
                        registry.event(db,key,2,"promoted",{})
                    path = second
                    attempt(ValueError)
                    print("ACTIVATION_GATES", label, lookup.__name__, "PASS", flush=True)
