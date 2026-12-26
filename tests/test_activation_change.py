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
                self.assertFalse(output.exists())
                self.assertNotIn("artifact",end["detail"])
                self.assertEqual(node.preflight(path)["status"],"MATCH")
                again = node.operate(task())["events"]
                self.assertEqual(again[-1]["detail"]["artifact"],expected)
