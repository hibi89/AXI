"""Independent answers for held-out arithmetic checks."""
from contextlib import chdir
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi import registry, transform
from axi.task import digest
from test_induction import EXAMPLES, ROOT


class LessonChecks(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(tmp))
        self.task = json.loads((ROOT/"fixtures/cart.json").read_bytes())
        self.enterContext(patch("axi.model.Ollama.generate", side_effect=AssertionError("unexpected model")))

    def draft(self, pairs):
        preview = transform.induce(self.task, pairs)
        draft = transform.induce(self.task, pairs, preview["evidence"])
        item = registry.search(draft["node"])[-1]
        return item["node"],item["version"],item["sha256"]

    def test_fresh_and_validated(self):
        pairs = EXAMPLES + [[dict(prices=[],discount=i),0] for i in range(7,36)]
        ref = self.draft(pairs)
        with patch.object(transform.Program, "run", side_effect=AssertionError("no answers")):
            data = transform.lesson_challenge(*ref)
        self.assertEqual(data["cases"][0],dict(prices=[],discount=36))
        self.assertTrue(all(x not in [p[0] for p in pairs] for x in data["cases"]))
        self.assertEqual(set(data), {"items","scalar","objective","cases"})
        answers = [0,4,0,115]
        for bad in ([],[0]*4,[False,4,0,115],[0,4,0,1<<96]):
            with self.assertRaises(ValueError):
                transform.check_lesson(*ref,data,bad)
        with self.assertRaises(ValueError):
            transform.check_lesson(*ref,dict(data,cases=[]),answers)
        self.assertFalse(Path(".axi/checks").exists())
        result = transform.check_lesson(*ref,data,answers)
        self.assertEqual(result["state"], "validated")
        saved = json.loads(Path(result["file"]).read_bytes())
        self.assertEqual(saved, [[x,y] for x,y in zip(data["cases"],answers)])
        self.assertEqual(digest(saved), result["suite_digest"])
        with self.assertRaises(ValueError):
            transform.check_lesson(*ref,data,answers)

    def test_collision_and_revocation(self):
        ref = self.draft(EXAMPLES)
        data = transform.lesson_challenge(*ref)
        answers = [0,4,0,115]
        sha = digest([[x,y] for x,y in zip(data["cases"],answers)])
        file = Path(".axi/checks",sha+".json")
        file.parent.mkdir()
        file.write_bytes(b"prior")
        with self.assertRaises(ValueError):
            transform.check_lesson(*ref,data,answers)
        self.assertEqual(file.read_bytes(), b"prior")
        self.assertEqual(registry.search(ref[0])[0]["status"], "draft")
        registry.change(*ref[:2],"revoke","synthetic")
        with self.assertRaises(ValueError):
            transform.check_lesson(*ref,data,[0,4,0,100])
        self.assertEqual(list(file.parent.iterdir()), [file])
