import json
import os
import tempfile
import unittest
from pathlib import Path

from axi.__main__ import solve
from axi.domains import evidence, review, workflow, table
from axi.storage import execute, submit

BASE = Path(__file__).resolve().parents[1] / "fixtures"


class Domains(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def run_case(self, name, state="COMPLETED"):
        task = json.loads((BASE / (name + ".json")).read_bytes())
        final = execute(submit(task), solve)["events"][-1]
        self.assertEqual(final["state"], state)
        return json.loads((Path(".axi/objects") / final["detail"]["artifact"]).read_bytes()), task["case"]

    def test_table(self):
        value, case = self.run_case("frontend.table")
        self.assertNotIn("<script>", value["html"])
        self.assertIn("&lt;script&gt;", value["html"])
        self.assertEqual(value["html"].count('scope="col"'), 2)
        case["rows"][0].clear()
        with self.assertRaises(ValueError):
            table(case)

    def test_research(self):
        value, case = self.run_case("research.evidence", "HOLD")
        self.assertEqual(value["disputed"], ["units"])
        case["sources"].pop()
        self.assertEqual(evidence(case)["status"], "OK")
        case["as_of"] = "2027-02-01"
        self.assertEqual(evidence(case)["status"], "HOLD")

    def test_review(self):
        value, case = self.run_case("qa.python")
        self.assertEqual(value["findings"], [dict(rule="mutable-default", line=1),
                                             dict(rule="bare-except", line=4)])
        self.assertEqual(review({"source": "def f(items=None): return items"})["findings"], [])

    def test_workflow(self):
        value, case = self.run_case("workflow.events")
        self.assertEqual(value, dict(states={"A": "done"}, applied=3, duplicates=1))
        case["events"][2]["state"] = "done"
        with self.assertRaises(ValueError):
            workflow(case)
