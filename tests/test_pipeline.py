from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.registry import extract, verify, change
from axi.storage import submit, execute, ledger
from axi.task import digest
from axi.transfer import export_run, inspect_export

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Pipeline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.base = json.loads((ROOT / "cart.json").read_bytes())
        self.spec = deepcopy(self.base)
        self.spec["family"] = "backend.pipeline"
        self.spec["objective"] = self.spec["requirements"][0]["text"] = "Combine goods and delivery."
        self.spec["evaluator_version"] = self.spec["requirements"][0]["acceptance_ref"] = "pipeline.v1"
        self.spec["constraints"]["budget"] = 3
        self.spec["case"] = dict(inputs=dict(prices=[10, 20], distance=4), steps={})
        self.steps = self.spec["case"]["steps"]
        self.goods = self.add("goods", "Sum goods", "sum(prices)", {"prices":"input.prices"},
                              [[{"prices":[n]}, n] for n in range(4)])
        self.fee = self.add("fee", "Double distance", "distance*2", {"distance":"input.distance"},
                            [[{"distance":n}, 2*n] for n in range(4)])
        self.add("finish", "Add goods and fee", "goods+fee", {"goods":"step.goods", "fee":"step.fee"},
                 [[{"goods":n, "fee":1}, n+1] for n in range(4)])

    def add(self, name, title, expression, edges, cases):
        task = deepcopy(self.base)
        task["requirements"][0]["text"] = task["objective"] = title
        task["case"] = cases[0][0]
        src = submit(task)
        execute(src, lambda t: solve(t, supplied=dict(expression=expression)))
        body = extract(src)
        node, v = body["node"], body["version"]
        verify(node, v, cases[1:])
        change(node, v, "promote", "test")
        self.steps[name] = dict(node=node, version=v, sha256=digest(body), args=edges)
        return node

    def check_run(self, expected, reused):
        run = submit(self.spec)
        with patch("axi.model.local_model", side_effect=AssertionError("model")):
            events = automatic(run, "unused")["events"]
        self.assertEqual(events[-1]["state"], "COMPLETED")
        self.assertEqual(events[-1]["detail"]["artifact"], digest({"value": expected}))
        info = events[-2]["detail"]
        self.assertNotIn("_pipeline_values", info)
        self.assertEqual(info["model_calls"], 0)
        self.assertEqual({s["name"] for s in info["steps"] if s["reused_run"]}, reused)
        return run

    def switch_back(self, name):
        old = self.steps[name]
        inputs = {
            "goods": ("Sum goods", "sum(prices)", [[{"prices":[n]}, n] for n in range(4)]),
            "fee": ("Double distance", "distance*2", [[{"distance":n}, 2*n] for n in range(4)]),
            "finish": ("Add goods and fee", "goods+fee", [[{"goods":n,"fee":1}, n+1] for n in range(4)]),
        }
        title, expression, cases = inputs[name]
        key = self.add(name, title, expression, old["args"], cases)
        self.assertEqual(key, old["node"])
        self.assertGreater(self.steps[name]["version"], old["version"])
        change(key, old["version"], "rollback", "return to original")
        self.steps[name] = old

    def assert_held_clean(self, run, end, reason):
        self.assertEqual((end["state"], end["detail"]["reason"]), ("HOLD", reason))
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())
        with ledger() as db:
            for table in ("pipeline_values", "pipeline_progress"):
                self.assertIsNone(db.execute("SELECT 1 FROM "+table+" WHERE run=?", (run,)).fetchone())

    def test_reactivation_lineage(self):
        self.check_run(38, set())
        self.check_run(38, set(self.steps))
        for name, reused in (("goods", {"fee"}), ("fee", {"goods"}), ("finish", {"goods", "fee"})):
            self.switch_back(name)
            self.check_run(38, reused)
            self.check_run(38, set(self.steps))
            print("PIPELINE_SCOPE", json.dumps(dict(changed=name, reused=sorted(reused), repeat=3)), flush=True)

    def test_reactivation_before_commit(self):
        from axi.graph import run_pipeline
        self.check_run(38, set())
        def race(*args):
            result = run_pipeline(*args)
            self.switch_back("finish")
            return result
        run = submit(self.spec)
        with patch("axi.graph.run_pipeline", race):
            end = automatic(run)["events"][-1]
        self.assert_held_clean(run, end, "approval_changed")
        self.check_run(38, {"goods", "fee"})

    def test_reactivation_after_exit(self):
        from axi.graph import resume_pipeline
        self.check_run(38, set())
        run = self.crash()
        self.switch_back("fee")
        end = resume_pipeline(run)["events"][-1]
        self.assert_held_clean(run, end, "pipeline_checkpoint_scope_changed")
        self.check_run(38, {"goods"})

    def test_join(self):
        self.check_run(38, set())
        with patch("axi.expression.Program.run", side_effect=AssertionError("recomputed")):
            self.check_run(38, set(self.steps))
        self.spec["case"]["inputs"]["distance"] = 7
        self.check_run(44, {"goods"})
        self.spec["case"]["inputs"]["prices"] = [15, 15]
        run = self.check_run(44, {"fee", "finish"})
        exported = Path(export_run(run)["file"])
        self.assertEqual(inspect_export(exported, self.spec)["status"], "REFERENCES_MATCH")
        change(self.fee, 1, "revoke", "test")
        self.assertEqual(inspect_export(exported, self.spec)["status"], "HOLD")
        self.assertEqual(automatic(submit(self.spec))["events"][-1]["state"], "HOLD")

    def test_version(self):
        self.check_run(38, set())
        old = deepcopy(self.spec)
        self.add("fee", "Double distance", "distance+distance", {"distance":"input.distance"},
                 [[{"distance":n}, 2*n] for n in range(4)])
        self.assertEqual(automatic(submit(old))["events"][-1]["state"], "HOLD")
        self.check_run(38, {"goods"})
        self.spec["constraints"]["budget"] = 4
        self.check_run(38, set())

    def test_invalid(self):
        for bad in ("step.finish", "step.missing", "input.unknown"):
            task = deepcopy(self.spec)
            task["case"]["steps"]["goods"]["args"]["prices"] = bad
            with self.assertRaises(ValueError):
                submit(task)
        self.spec["constraints"]["budget"] = 2
        with self.assertRaises(ValueError):
            submit(self.spec)
        self.spec["constraints"]["budget"] = 3
        self.steps["goods"]["sha256"] = "0"*64
        self.assertEqual(automatic(submit(self.spec))["events"][-1]["state"], "HOLD")

    def test_commit_guard(self):
        from axi.graph import run_pipeline
        def race(*args):
            result = run_pipeline(*args)
            change(self.goods, 1, "revoke", "concurrent")
            return result
        run = submit(self.spec)
        with patch("axi.graph.run_pipeline", race):
            self.assertEqual(automatic(run)["events"][-1]["state"], "HOLD")
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())
        with ledger() as db:
            self.assertFalse(db.execute("SELECT 1 FROM pipeline_values WHERE run=?", (run,)).fetchone())

    def test_impact_and_refresh(self):
        from axi.graph import prepare_pipeline
        from axi.audit import impact
        from axi.expression import Program
        from axi.transform import revalidate
        title = "Double distance below four, otherwise triple"
        cases = [[{"distance":n}, 2*n] for n in range(4)]
        self.fee = self.add("fee", title, "distance*2", {"distance":"input.distance"}, cases)
        draft = deepcopy(self.spec)
        for step in draft["case"]["steps"].values():
            del step["version"], step["sha256"]
        source = Path("draft.json")
        source.write_text(json.dumps(draft), encoding="utf8")
        path = Path(prepare_pipeline(source)["file"])
        self.assertEqual(json.loads(path.read_bytes()), self.spec)
        run = self.check_run(38, set())
        fresh_cases = [[{"distance":n}, 3*n] for n in (4, 5, 6)]
        self.assertEqual(revalidate(self.fee, 1, cases[1:], fresh_cases)["state"], "quarantined")
        self.assertEqual(impact(self.fee, 1)["items"][-1]["outcome"], "NO_REPLACEMENT")
        self.add("fee", title, "distance*2 if distance<4 else distance*3",
                 {"distance":"input.distance"}, cases + fresh_cases)
        fresh = prepare_pipeline(path, refresh=True)
        self.assertEqual(json.loads(Path(fresh["file"]).read_bytes()), self.spec)
        self.assertNotEqual(path, Path(fresh["file"]))
        self.assertEqual(json.loads(path.read_bytes())["case"]["steps"]["fee"]["version"], 1)
        calls = []
        original = Program.run
        def track(program, args):
            calls.append(sorted(args))
            return original(program, args)
        with patch.object(Program, "run", track):
            result = impact(self.fee, 1)
        item = next(r for r in result["items"] if r["run_id"] == run)
        self.assertNotIn(["prices"], calls)
        self.assertEqual(item["direct"], ["fee"])
        self.assertEqual(item["affected"], ["fee", "finish"])
        self.assertEqual(item["changed"], ["fee", "finish"])
        self.assertEqual(item["outcome"], "CHANGED")
        self.check_run(42, {"goods"})
        print("PIPELINE_IMPACT", json.dumps({k:item[k] for k in
              ("direct", "affected", "changed", "outcome")}), flush=True)
        change(self.goods, 1, "revoke", "test")
        after = impact(self.fee, 1)
        self.assertEqual(after["items"][-1]["outcome"], "OTHER_DEPENDENCY_CHANGED")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_pipeline_menu(self):
        from axi.ui import Desk, tk
        from axi.storage import report
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        draft = deepcopy(self.spec)
        for step in draft["case"]["steps"].values():
            del step["version"], step["sha256"]
        path = Path("draft.json")
        path.write_text(json.dumps(draft), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(path)), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            desk.pipeline_menu.invoke(0)
        run = desk.selected()
        self.assertEqual(report(run)["events"][0]["detail"]["task_digest"], digest(self.spec))
        self.assertEqual(automatic(run)["events"][-1]["detail"]["artifact"], digest({"value": 38}))

    def test_measure_reuse(self):
        import time
        pairs = []
        self.check_run(38, set())
        for rep in range(8):
            sample = {}
            for method in (("fresh", "shared") if rep % 2 else ("shared", "fresh")):
                self.spec["task_id"] = "demo" if method == "shared" else f"fresh-{rep}"
                run = submit(self.spec)
                start = time.perf_counter_ns()
                events = automatic(run)["events"]
                elapsed = time.perf_counter_ns() - start
                detail = events[-2]["detail"]
                self.assertEqual(events[-1]["detail"]["artifact"], digest({"value":38}))
                hits = sum(bool(s["reused_run"]) for s in detail["steps"])
                self.assertEqual(hits, 3 if method == "shared" else 0)
                sample[method] = [elapsed, detail["solve_ns"], hits]
            pairs.append(sample)
        print("PIPELINE_NS", json.dumps(pairs), flush=True)

    def crash(self, point="step"):
        import subprocess
        import sys
        from axi.storage import report
        run = submit(self.spec)
        code = """
import os, sys
from axi import graph, storage
from axi.__main__ import automatic
point = sys.argv[2]
if point == "step":
    save = graph._save_stage
    def stop(*args):
        save(*args)
        if args[3] == 0:
            os._exit(61)
    graph._save_stage = stop
else:
    publish = storage.Broker.execute
    def stop(*args):
        publish(*args)
        os._exit(62)
    storage.Broker.execute = stop
automatic(sys.argv[1])
"""
        child = subprocess.run([sys.executable, "-I", "-c", code, run, point], timeout=30)
        self.assertEqual(child.returncode, 61 if point == "step" else 62)
        self.assertEqual(report(run)["events"][-1]["state"], "RUNNING" if point == "step" else "EVALUATING")
        return run

    def test_resume_partial(self):
        from axi.expression import Program
        from axi.graph import resume_pipeline
        from axi.storage import exclusive
        run = self.crash()
        with exclusive(run), self.assertRaises(OSError):
            resume_pipeline(run)
        calls = []
        original = Program.run
        def track(program, args):
            calls.append(sorted(args))
            return original(program, args)
        with patch.object(Program, "run", track):
            events = resume_pipeline(run)["events"]
        self.assertEqual(calls, [["prices"], ["fee", "goods"]])
        steps = events[-2]["detail"]["steps"]
        self.assertEqual([s["restored"] for s in steps], [True, False, False])
        self.assertEqual(events[-1]["detail"]["artifact"], digest({"value":38}))
        with self.assertRaises(ValueError):
            resume_pipeline(run)
        with ledger() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM pipeline_progress WHERE run=?", (run,)).fetchone(), (0,))
        print("PIPELINE_RECOVERY", json.dumps(dict(checkpoint=steps[0]["name"], calls=calls,
                                                 restored=sum(s["restored"] for s in steps))), flush=True)

    def test_resume_published(self):
        from axi.graph import resume_pipeline
        run = self.crash("output")
        output = Path(".axi/workspaces") / run / "out/result.json"
        original = output.read_bytes()
        output.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "output mismatch"):
            resume_pipeline(run)
        self.assertEqual(output.read_bytes(), b"{}")
        output.write_bytes(original)
        with patch("axi.expression.Program.run", side_effect=AssertionError("recomputed")):
            events = resume_pipeline(run)["events"]
        self.assertEqual(events[-1]["state"], "COMPLETED")
        self.assertEqual(sum(s["restored"] for s in events[-2]["detail"]["steps"]), 3)
        self.assertEqual(sum(e["state"] == "COMPLETED" for e in events), 1)

    def test_resume_changed_authority(self):
        from axi.graph import resume_pipeline
        from axi.transform import revalidate
        run = self.crash()
        baseline = [[{"distance":n}, 2*n] for n in range(1,4)]
        fresh = [[{"distance":n}, 2*n] for n in range(4,7)]
        revalidate(self.fee, 1, baseline, fresh)
        final = resume_pipeline(run)["events"][-1]
        self.assertEqual((final["state"], final["detail"]["reason"]),
                         ("HOLD", "pipeline_checkpoint_scope_changed"))
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())

    def test_resume_damage_and_cancel(self):
        from axi.graph import resume_pipeline
        from axi.storage import control
        run = self.crash()
        with ledger() as db:
            db.execute("UPDATE pipeline_progress SET value='100' WHERE run=? AND position=0", (run,))
        with self.assertRaisesRegex(ValueError, "corrupt pipeline checkpoint"):
            resume_pipeline(run)
        run = self.crash()
        self.assertEqual(control(run, "cancel")["state"], "CANCELLED")
        with self.assertRaises(ValueError):
            resume_pipeline(run)
        with ledger() as db:
            self.assertFalse(db.execute("SELECT 1 FROM pipeline_progress WHERE run=?", (run,)).fetchone())
        self.check_run(38, set())

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_resume_menu(self):
        import time
        from axi.storage import report
        from axi.ui import Desk, tk
        run = self.crash()
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(run)
        desk.pipeline_menu.invoke(2)
        deadline = time.monotonic() + 20
        while desk.pending is not None and time.monotonic() < deadline:
            window.update()
            time.sleep(0.02)
        self.assertIsNone(desk.pending)
        events = report(run)["events"]
        self.assertEqual(events[-1]["state"], "COMPLETED")
        self.assertTrue(events[-2]["detail"]["steps"][0]["restored"])
        self.assertEqual(desk.queue.set(run, "state"), "COMPLETED")
        self.assertTrue(desk.buttons["실행"].instate(["!disabled"]))

    def test_shared_payload(self):
        from axi.audit import inspect_store, impact
        from axi.task import canonical
        from axi.graph import load_value
        # One sorted intermediate recurs across separate executions.
        cases = [[{"prices":[n,0]}, [0,n]] for n in range(1,5)]
        self.add("sort", "Sort ascending", "sorted(prices)", {"prices":"input.prices"}, cases)
        self.steps["goods"]["args"]["prices"] = "step.sort"
        self.spec["constraints"]["budget"] = 4
        data = list(range(1400,1000,-1))
        self.spec["case"]["inputs"]["prices"] = data
        self.check_run(sum(data)+8, set())
        for _ in range(3):
            self.check_run(sum(data)+8, set(self.steps))
        info = inspect_store()["pipeline_storage"]
        self.assertEqual((info["values"],info["references"],info["shared_objects"]), (16,4,1))
        self.assertLess(info["stored_bytes"], info["logical_bytes"])
        self.assertEqual(info["logical_bytes"], 4 * sum(len(canonical(x)) for x in
                         (sorted(data), 8, sum(data), sum(data)+8)))
        with ledger() as db:
            self.assertEqual(db.execute("SELECT typeof(payload) FROM pipeline_pool").fetchone(), ("blob",))
            db.execute("UPDATE pipeline_pool SET payload=?", (canonical(sorted(data)),))
        self.check_run(sum(data)+8, set(self.steps))
        with ledger() as db:
            self.assertEqual(load_value(db, canonical(data)), data)
            self.assertEqual(load_value(db, canonical("@sha256:example")), "@sha256:example")
        self.add("fee", "Double distance", "distance+distance", {"distance":"input.distance"},
                 [[{"distance":n}, 2*n] for n in range(4)])
        result = impact(self.fee, 1)
        graphs = [x for x in result["items"] if x["route"] == "PIPELINE"]
        self.assertEqual([x["outcome"] for x in graphs], ["SAME"]*5)
        with ledger() as db:
            db.execute("UPDATE pipeline_pool SET payload='[]'")
        audit = inspect_store()
        self.assertTrue(any(i["code"] == "pipeline_payload_corrupt" for i in audit["issues"]))
        self.assertIsNone(audit["pipeline_storage"]["logical_bytes"])
        with self.assertRaisesRegex(ValueError, "damaged pipeline payload"):
            automatic(submit(self.spec))
        with ledger() as db:
            db.execute("DELETE FROM pipeline_pool")
        audit = inspect_store()
        self.assertTrue(any(i["code"] == "pipeline_payload_missing" for i in audit["issues"]))
        with self.assertRaisesRegex(ValueError, "missing pipeline payload"):
            automatic(submit(self.spec))

    def test_compressed_bounds(self):
        import zlib
        from axi.graph import decode_payload, encode_payload
        plain = "x" * 32768
        self.assertEqual(decode_payload(encode_payload(plain)), plain)
        self.assertEqual(decode_payload(plain), plain)
        for data in (zlib.compress(b"x"*32769), b"bad", zlib.compress(b"ok")[:-1],
                     zlib.compress(b"ok") + b"unrelated", zlib.compress(b"x" * 1000000)):
            with self.assertRaises(ValueError):
                decode_payload(data)

    def test_page_allocation(self):
        import sqlite3
        from axi.graph import store_value
        from axi.task import canonical
        measurements = {}
        for unique in (1, 128):
            for method in ("inline", "shared", "packed"):
                db = sqlite3.connect(":memory:")
                try:
                    db.execute("PRAGMA page_size=4096")
                    db.execute("""CREATE TABLE pipeline_values(
                        run TEXT,name TEXT,signature TEXT,value TEXT,PRIMARY KEY(run,name))""")
                    db.execute("CREATE INDEX pipeline_lookup ON pipeline_values(signature)")
                    for i in range(128):
                        value = list(range(1000+i%unique,1400+i%unique))
                        if method == "shared":
                            with patch("axi.graph.encode_payload", lambda data: data):
                                raw = store_value(db, value)
                        else:
                            raw = canonical(value) if method == "inline" else store_value(db, value)
                        db.execute("INSERT INTO pipeline_values VALUES(?,?,?,?)",
                                   (f"{i:032x}", "sorted", digest(value), raw))
                    db.commit()
                    size = db.execute("PRAGMA page_size").fetchone()[0]
                    pages = db.execute("PRAGMA page_count").fetchone()[0]
                    measurements[method+str(unique)] = size*pages
                finally:
                    db.close()
        self.assertLess(measurements["shared1"], measurements["inline1"])
        self.assertLess(measurements["packed128"], measurements["inline128"])
        print("POOL_BYTES", json.dumps(measurements), flush=True)

    def test_corruption(self):
        run = self.check_run(38, set())
        with ledger() as db:
            db.execute("UPDATE pipeline_values SET value='999' WHERE run=? AND name='goods'", (run,))
        with self.assertRaisesRegex(ValueError, "cache mismatch"):
            automatic(submit(self.spec))
