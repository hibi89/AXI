import json
import tempfile
import unittest
from argparse import Namespace
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from axi import graph, node, registry, transform
from axi.storage import report, submit, ledger
from test_activation_cost import build, fixture


class ActivationChange(unittest.TestCase):
    def test_same_version_after_switch(self):
        for label in ("settlement","cart"):
            with self.subTest(family=label), tempfile.TemporaryDirectory() as tmp, chdir(tmp):
                spec, key, expected, path, _, source = build(label)
                registry.extract(source)
                registry.verify(key,2,fixture("cart-validation") if label=="cart" else None)
                def identity():
                    with ledger() as db:
                        return db.execute("SELECT a.version,v.hash,MAX(c.seq) FROM active a "
                                          "JOIN versions v USING(node,version) JOIN changes c USING(node,version) "
                                          "WHERE a.node=? GROUP BY a.version,v.hash", (key,)).fetchone()
                before = identity()
                def switch():
                    registry.change(key,2,"promote","temporary")
                    registry.change(key,1,"rollback","back")
                def task():
                    return Namespace(op="run", file=path, run_id=submit(spec))
                module, fn = (transform,"run") if label=="cart" else (graph,"run_graph")
                real = getattr(module,fn)
                def changed(*a,**kw):
                    output = real(*a,**kw)
                    switch()
                    return output
                args = task()
                with patch.object(module,fn,changed):
                    try:
                        node.operate(args)
                    except PermissionError:
                        pass
                end = report(args.run_id)["events"][-1]
                output = Path(".axi/workspaces")/args.run_id/spec["output_schema"]["path"]
                after = identity()
                self.assertEqual(before[:2],after[:2])
                self.assertGreater(after[2],before[2])
                print("ACTIVATION_CHANGE", json.dumps(dict(label=label, state=end["state"],
                                                          published=output.exists(), version=before[0], same_hash=before[1]==after[1], seq=[before[2],after[2]])),flush=True)
                self.assertEqual(end["state"],"HOLD")
                self.assertEqual(end["detail"]["reason"],"node_activation_changed")
                self.assertEqual(end["detail"]["model_calls"],0)
                self.assertFalse(output.exists())
                self.assertNotIn("artifact",end["detail"])
                self.assertEqual(node.preflight(path)["status"],"MATCH")
                again = node.operate(task())["events"]
                self.assertEqual(again[-1]["detail"]["artifact"],expected)

    def test_checkpoint_scope(self):
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            spec,key,expected,path,_,source = build("settlement")
            registry.extract(source)
            registry.verify(key,2)
            def issue():
                return Namespace(op="run",file=path,run_id=submit(spec))
            original = graph.operate
            def interrupt(op,*args):
                if op == "COUNT":
                    raise KeyboardInterrupt()
                return original(op,*args)
            pending = issue()
            with patch.object(graph,"operate",interrupt), self.assertRaises(KeyboardInterrupt):
                node.operate(pending)
            pending.resume = True
            first = node.operate(issue())["events"]
            cached = node.operate(issue())["events"][-2]["detail"]["steps"]
            self.assertTrue(all(x["reused_run"] for x in cached))
            registry.change(key,2,"promote","swap")
            registry.change(key,1,"rollback","back")
            with patch.object(graph,"run_graph") as walk, self.assertRaisesRegex(PermissionError,"node_activation_changed"):
                node.operate(pending)
            walk.assert_not_called()
            event = report(pending.run_id)["events"][-1]
            self.assertEqual(event["state"],"HOLD")
            self.assertNotIn("artifact",event["detail"])
            after = node.operate(issue())["events"]
            self.assertNotEqual(first[-2]["detail"]["activation"],after[-2]["detail"]["activation"])
            self.assertEqual(after[-1]["detail"]["artifact"],expected)
            steps = after[-2]["detail"]["steps"]
            self.assertTrue(all(not x["reused_run"] and not x["restored"] for x in steps))
            reuse = node.operate(issue())["events"][-2]["detail"]["steps"]
            self.assertTrue(all(x["reused_run"] for x in reuse))
            print("CHECKPOINT_CHANGE",json.dumps(dict(before=len(cached), after=0, again=len(reuse),
                                                       resume=event["detail"]["reason"])),flush=True)

    def test_unrelated(self):
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            spec,key,expected,path,_,_ = build("settlement")
            other = build("cart")[1]
            real = graph.run_graph
            def changed(*a,**kw):
                result = real(*a,**kw)
                registry.change(other,1,"revoke","unrelated")
                return result
            with patch.object(graph,"run_graph",changed):
                events = node.operate(Namespace(op="run", file=path, run_id=submit(spec)))["events"]
            self.assertEqual(events[-1]["detail"]["artifact"],expected)
            self.assertEqual(events[-2]["detail"]["model_calls"],0)

    def test_unversioned_resume(self):
        from axi import storage
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            spec,_,_,path,_,_ = build("settlement")
            pending = Namespace(op="run",file=path,run_id=submit(spec))
            real = storage.record
            def legacy(db, run, state, detail):
                if state=="RUNNING":
                    detail = {k:v for k,v in detail.items() if k!="node_activation"}
                return real(db,run,state,detail)
            with patch.object(storage,"record",legacy), patch.object(graph,"operate",side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                node.operate(pending)
            pending.resume = True
            with self.assertRaisesRegex(PermissionError,"node_activation_unknown"):
                node.operate(pending)
            self.assertEqual(report(pending.run_id)["events"][-1]["state"],"HOLD")
