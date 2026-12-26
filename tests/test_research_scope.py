"""Public offline research cases. Expectations are independent of the solver."""
from contextlib import chdir
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic
from axi.storage import report, submit
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1]/"fixtures"


def example(version=2):
    suffix = ".v2" if version == 2 else ""
    return json.loads((ROOT/f"research.evidence{suffix}.json").read_bytes())


def cases():
    base = example()["case"]
    a,b = base["sources"]
    peer = dict(b, environment=a["environment"])
    old = dict(peer, expires="2026-12-24")
    # name, sources, v1 decision, v2 expected recommendation or reason
    return [
        ("environment",[a,b],"HOLD","REVIEW_CHANGE"),
        ("version",[a,dict(peer,target_version="2.10")],"HOLD","REVIEW_CHANGE"),
        ("subject",[a,dict(peer,subject="buffer_size")],"OK","REVIEW_CHANGE"),
        ("only_other",[b],"OK","no_applicable_source"),
        ("empty",[],"REJECT","no_applicable_source"),
        ("expired_other",[a,dict(b,expires="2026-12-24")],"HOLD","REVIEW_CHANGE"),
        ("expired_target",[a,old],"HOLD","expired_source"),
        ("all_expired",[old],"HOLD","expired_source"),
        ("last_day",[dict(a,expires=base["as_of"])],"OK","REVIEW_CHANGE"),
        ("agreement",[a,dict(peer,value=a["value"])],"OK","REVIEW_CHANGE"),
        ("keep",[dict(a,value=base["current"])],"OK","KEEP"),
        ("conflict",[a,peer],"HOLD","conflicting_values"),
        ("fragment",[a,dict(peer,url=a["url"]+"#other")],"REJECT","REJECT"),
        ("bad_date",[a,dict(b,checked="2026-12-26")],"REJECT","REJECT"),
        ("invalid_source",[a,dict(b,url="file:///tmp/data")],"REJECT","REJECT"),
        ("blank_version",[dict(a,source_version=" ")],"OK","REJECT"),
        ("missing_version",[{k:v for k,v in a.items() if k!="target_version"}],"OK","REJECT"),
    ]


def build(sources, version):
    task = example(version)
    if version == 1:
        keys = task["case"]["sources"][0]
        sources = [{k:item[k] for k in keys} for item in sources]
    task["case"]["sources"] = sources
    return task


class ResearchScope(unittest.TestCase):
    def attempt(self, task):
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
             patch("socket.socket.connect", side_effect=AssertionError("network")), \
             patch("axi.model.Ollama.generate", side_effect=AssertionError("model")):
            run = submit(task)
            path = Path(".axi/workspaces")/run/"out/result.json"
            try:
                automatic(run)
            except ValueError:
                final = report(run)["events"][-1]
                self.assertEqual(final["state"], "FAILED")
                self.assertEqual(final["detail"]["usage"], [])
                self.assertNotIn("artifact", final["detail"])
                self.assertFalse(path.exists())
                self.assertFalse(Path(".axi/objects").exists())
                return "REJECT", None
            metrics, final = report(run)["events"][-2:]
            self.assertEqual(metrics["detail"]["model_calls"],0)
            self.assertEqual(metrics["detail"]["tool"],task["evaluator_version"])
            raw = path.read_bytes()
            sha = final["detail"]["artifact"]
            self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
            self.assertEqual((Path(".axi/objects")/sha).read_bytes(), raw)
            obj = json.loads(raw)
            self.assertIs(obj["online_verified"],False)
            self.assertEqual(final["state"],"HOLD" if obj["status"]=="HOLD" else "COMPLETED")
            return obj["status"], obj

    def test_matrix(self):
        for name, docs, prior, expected in cases():
            with self.subTest(name=name):
                v1, _ = self.attempt(build(docs,1))
                task = build(docs,2)
                original = deepcopy(task)
                state, result = self.attempt(task)
                actual = state
                if result:
                    actual = result["recommendation"] if state=="OK" else result["reasons"][0]
                print("RESEARCH_SCOPE", json.dumps(dict(case=name,v1=v1,v2=actual)), flush=True)
                self.assertEqual((v1,actual),(prior,expected))
                self.assertEqual(task,original)
                if not result:
                    continue
                self.assertEqual(result["input_digest"],digest(task["case"]))
                self.assertEqual(result["current"],"8")
                self.assertEqual(result["as_of"],"2026-12-25")
                self.assertCountEqual(result["applicable"] + result["expired"] +
                                      [row["source"] for row in result["excluded"]],docs)
                if state=="HOLD":
                    self.assertNotIn("recommendation",result)
                    self.assertNotIn("value",result)
                else:
                    self.assertEqual(result["value"], "8" if expected=="KEEP" else "16")
                if name in ("environment","version","subject"):
                    key = "target_version" if name=="version" else name
                    self.assertEqual(result["excluded"],[dict(source=docs[1],reasons=[key])])
                if len(docs)>1:
                    _, reverse = self.attempt(build(docs[::-1],2))
                    self.assertNotEqual(reverse.pop("input_digest"), result.pop("input_digest"))
                    self.assertEqual(reverse,result)

    def test_multiple_reasons(self):
        a,b = example()["case"]["sources"]
        expired = dict(a,url="https://three.example.test",expires="2026-12-24")
        state, result = self.attempt(build([a,dict(b,environment="cpu-4"),expired],2))
        self.assertEqual(state,"HOLD")
        self.assertEqual(result["reasons"],["expired_source","conflicting_values"])
        self.assertEqual(result["expired"],[expired])
        self.assertNotIn("recommendation",result)

    def test_mixed_contract(self):
        task = example()
        task["requirements"][0]["acceptance_ref"] = "research.evidence.v1"
        self.assertEqual(self.attempt(task),("REJECT",None))
