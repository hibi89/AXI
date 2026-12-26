"""Public synthetic HTML and static review comparison. No remote retrieval or model."""
from collections import Counter
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest

from axi.__main__ import automatic
from axi.storage import report, submit
from axi.transfer import export_table
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/domain80/v1"


def read(name):
    return (DATA / name).read_bytes().replace(b"\r\n", b"\n")


def attempt(item, arm):
    family = "frontend.table" if arm == "table" else "qa.python"
    task = json.loads((ROOT / f"fixtures/{family}.json").read_bytes())
    task.update(task_id=item["id"], case=item["case"] if arm == "table" else {"source": item["source"]})
    if arm == "v2":
        task["objective"] = task["evaluator_version"] = "qa.python.v2"
        task["requirements"][0].update(text=task["objective"], acceptance_ref=task["objective"])
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        run = submit(task)
        error = None
        try:
            automatic(run)
        except (ValueError, SyntaxError) as exc:
            error = type(exc).__name__
        trace = report(run)["events"]
        last = trace[-1]
        path = Path(".axi/workspaces") / run / task["output_schema"]["path"]
        objects = Path(".axi/objects")
        if error:
            if (last["state"] == "FAILED"
                    and last["detail"]["reason"] == error and not last["detail"]["usage"]
                    and "artifact" not in last["detail"] and not path.exists()
                    and not objects.exists()):
                return "REJECT", None
            return "ERROR", None
        prior = trace[-2]
        if (prior["state"] != "EVALUATING" or prior["detail"]["route"] != "L1"
                or prior["detail"]["model_calls"] != 0):
            return "ROUTE_ERROR", None
        key = last["detail"]["artifact"]
        raw = (objects / key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != key or raw != path.read_bytes():
            return "OBJECT_ERROR", None
        result = json.loads(raw)
        if arm == "table":
            output = export_table(run)
            content = Path(output["file"]).read_bytes()
            if content.decode() != result["html"] or hashlib.sha256(content).hexdigest() != output["sha256"]:
                return "EXPORT_ERROR", None
        return last["state"], result



class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attrs = []
        self.values = []
        self.active = None

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if attrs:
            self.attrs.append((tag, sorted(attrs)))
        if tag in ("title", "caption", "th", "td"):
            self.active = tag
            self.values.append("")

    def handle_endtag(self, tag):
        self.tags.append("/" + tag)
        if tag == self.active:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.values[-1] += data

    def handle_comment(self, data):
        self.tags.append("comment")


def table_matches(data, result):
    parser = Structure()
    parser.feed(result["html"])
    parser.close()
    title, cols, rows = data["heading"], data["columns"], data["rows"]
    tags = "html meta meta meta title /title style /style body main section table caption /caption thead tr".split()
    tags += ["th", "/th"] * len(cols) + ["/tr", "/thead", "tbody"]
    tags += (["tr"] + ["td", "/td"] * len(cols) + ["/tr"]) * len(rows)
    tags += "/tbody /table /section /main /body /html".split()
    attrs = [("html", [("lang", "ko")]), ("meta", [("charset", "utf-8")]),
             ("meta", [("content", "width=device-width,initial-scale=1"), ("name", "viewport")]),
             ("meta", [("content", "default-src 'none'; style-src 'unsafe-inline'"),
                       ("http-equiv", "Content-Security-Policy")]),
             ("section", [("aria-label", title), ("tabindex", "0")])]
    attrs += [("th", [("scope", "col")])] * len(cols)
    values = [title, title] + cols + [str(row[c]) for row in rows for c in cols]
    return (result["rows"] == len(rows) and parser.tags == tags
            and parser.attrs == attrs and parser.values == values and parser.active is None)


def score(item, target, state, result):
    expected, found = Counter(), Counter()
    if target == "REJECT" or target is None:
        passed = state == "REJECT" and result is None
    elif target == "TABLE":
        passed = state == "COMPLETED" and table_matches(item["case"], result)
    else:
        expected = Counter((x["line"], x["rule"]) for x in target)
        if result:
            found = Counter((x["line"], x["rule"]) for x in result["findings"])
        passed = state == "COMPLETED" and result["executed"] is False and expected == found
    return dict(passed=passed, tp=(expected & found).total(), fp=(found - expected).total(),
                fn=(expected - found).total())


class Domain80(unittest.TestCase):
    def test_public_comparison(self):
        raw = read("cases.jsonl")
        cases = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual([c["id"] for c in cases], [f"{p}{i:02d}" for p in "TQ" for i in range(1, 41)])
        samples = []
        for case in cases:
            for arm in (["table"] if case["id"].startswith("T") else ["v1", "v2"]):
                start = time.perf_counter_ns()
                try:
                    state, result = attempt(json.loads(json.dumps(case)), arm)
                except Exception as exc:
                    state, result = type(exc).__name__, None
                samples.append((case, arm, state, result, time.perf_counter_ns() - start))
        labels = read("oracle.json")
        oracle = json.loads(labels)
        self.assertEqual(set(oracle), {c["id"] for c in cases})
        print("DOMAIN_HASH", hashlib.sha256(raw).hexdigest(), hashlib.sha256(labels).hexdigest(), flush=True)
        failed, counts = [], {arm: Counter() for arm in ("table", "v1", "v2")}
        for item, arm, state, result, ns in samples:
            key = item["id"]
            marks = score(item, oracle[key], state, result)
            counts[arm].update(marks)
            if not marks["passed"] and arm != "v1":
                failed.append(key)
            print("DOMAIN_SAMPLE", json.dumps(dict(id=key, arm=arm, state=state,
                  split=item["split"], ns=ns, **marks)), flush=True)
        print("DOMAIN_COUNTS", json.dumps(counts), flush=True)
        self.assertEqual(failed, [])
        self.assertEqual(counts["v2"]["tp"], 32)
        self.assertLess(counts["v2"]["fn"], counts["v1"]["fn"])
        self.assertLessEqual(counts["v2"]["fp"], counts["v1"]["fp"])
