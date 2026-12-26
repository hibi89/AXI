"""Public regression probes. The labels are fixed independently of the tool output."""
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from axi.__main__ import solve
from axi.storage import execute, report, submit
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class FieldCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def run_tool(self, family, case, state="COMPLETED"):
        task = json.loads((ROOT / (family + ".json")).read_bytes())
        task["case"] = case
        run = submit(task)
        try:
            execute(run, solve)
        except ValueError:
            if state != "FAILED":
                raise
        trace = report(run)["events"]
        self.assertEqual(trace[-1]["state"], state)
        if state == "FAILED":
            self.assertNotIn("artifact", trace[-1]["detail"])
            return
        self.assertEqual(trace[-2]["detail"]["model_calls"], 0)
        key = trace[-1]["detail"]["artifact"]
        result = json.loads((Path(".axi/objects") / key).read_bytes())
        self.assertEqual(digest(result), key)
        return result

    def test_review_labels(self):
        cases = [
            ("[]", True), ("{}", True), ("{1}", True), ("[i for i in ()]", True),
            ("{k:k for k in ()}", True), ("{x for x in ()}", True),
            ("([1],)", True), ("(0, ([],))", True), ("[] if flag else []", True),
            ("None", False), ("()", False), ("(1, 2)", False), ("'[]'", False),
            ("lambda: []", False), ("[1][0]", False), ("(i for i in ())", False)]
        counts = dict(tp=0, tn=0, fp=0, fn=0)
        for expr, expected in cases:
            source = f"async def f(*, arg={expr}): return arg"
            value = self.run_tool("qa.python", {"source": source})
            self.assertFalse(value["executed"])
            actual = any(x["rule"] == "mutable-default" for x in value["findings"])
            counts[("t" if actual == expected else "f") + ("p" if actual else "n")] += 1
        print("REVIEW_LABELS", json.dumps(counts))
        self.assertEqual(counts, dict(tp=9, tn=7, fp=0, fn=0))

    def test_research_labels(self):
        s = json.loads((ROOT / "research.evidence.json").read_bytes())["case"]["sources"][0]
        base = s["url"]
        cases = [
            ([s], "OK"),
            ([s, dict(s, url=base + "b", value="2")], "HOLD"),
            ([dict(s, expires="2026-12-24")], "HOLD"),
            ([dict(s, expires="2026-12-25")], "OK"),
            ([dict(s, checked="2026-12-26")], "FAILED"),
            ([s, dict(s, url=base + "#part")], "FAILED"),
            ([s, dict(s, url="https://ONE.example.test:443/a")], "FAILED"),
            ([dict(s, url="https://one.example.test:99999/a")], "FAILED"),
            ([dict(s, url="https://one.example.test/a b")], "FAILED"),
            ([dict(s, url="https://:pw@one.example.test/a")], "FAILED"),
            ([s, dict(s, url=base + "?sample=1")], "OK")]
        mismatches = []
        for i, (sources, label) in enumerate(cases):
            task = json.loads((ROOT / "research.evidence.json").read_bytes())
            task["case"]["sources"] = sources
            run = submit(task)
            try:
                execute(run, solve)
            except ValueError:
                pass
            status = report(run)["events"][-1]["state"]
            if status != ("COMPLETED" if label == "OK" else label):
                mismatches.append(i)
        print("RESEARCH_MISSES", json.dumps(mismatches))
        self.assertEqual(mismatches, [])

    def test_interleaved(self):
        events = [dict(order=o, id=str(i), state=s) for i, (o, s) in enumerate([
            ("A", "open"), ("B", "open"), ("B", "cancelled"), ("A", "approved"), ("A", "done")])]
        result = self.run_tool("workflow.events", dict(events=events + events))
        self.assertEqual(result, dict(states={"A": "done", "B": "cancelled"}, applied=5, duplicates=5))
        for extra in (dict(events[0], order="B"), dict(events[2], id="6", state="approved"),
                      dict(events[4], id="7")):
            self.run_tool("workflow.events", dict(events=events + [extra]), "FAILED")

    def test_table_integrity(self):
        from axi.transfer import export_table
        for family in ("qa.python", "frontend.table"):
            run = submit(json.loads((ROOT / (family + ".json")).read_bytes()))
            last = execute(run, solve)["events"][-1]
            if family == "qa.python":
                with self.assertRaises(ValueError):
                    export_table(run)
                continue
            path = Path(".axi/objects") / last["detail"]["artifact"]
            saved = export_table(run)
            self.assertEqual(Path(saved["file"]).read_bytes(), json.loads(path.read_bytes())["html"].encode())
            path.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                export_table(run)
            self.assertEqual(len(list(Path(".axi/exports").glob("*.html"))), 1)

    def test_rendered_table(self):
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if os.name == "nt":
            for root in ("ProgramFiles", "ProgramFiles(x86)"):
                if root in os.environ:
                    candidate = Path(os.environ[root]) / "Google/Chrome/Application/chrome.exe"
                    if candidate.is_file():
                        chrome = str(candidate)
                        break
        if not chrome:
            self.skipTest("Chrome unavailable")
        heading = "정산 & <표>"
        data = dict(heading=heading, columns=["항목", "금액"],
                    rows=[{"항목": "<script>" + "X"*180, "금액": -35}])
        document = self.run_tool("frontend.table", data)["html"]
        page = Path("probe.html").resolve()
        page.write_text('<meta charset="utf-8"><iframe width="320" height="240" srcdoc="' +
                        html.escape(document, quote=True) + '"></iframe>' + """
<script>
onload = () => {
 const d = document.querySelector('iframe').contentDocument;
 const s = d.querySelector('section');
 const ok = d.querySelector('caption').textContent === '정산 & <표>' &&
    d.querySelectorAll('th[scope=col]').length === 2 &&
    d.querySelector('td').textContent === '<script>' + 'X'.repeat(180) &&
    d.querySelector('td:last-child').textContent === '-35' &&
    !d.querySelector('script') && s.tabIndex === 0 &&
    s.scrollWidth > s.clientWidth && d.documentElement.scrollWidth <= 320;
 document.body.textContent = ok ? 'RENDER_OK' : 'RENDER_FAILED';
};
</script>""", encoding="utf8")
        raw = subprocess.check_output([chrome, "--headless", "--disable-background-networking",
              "--no-first-run", "--disable-sync", "--user-data-dir=" + str(Path("profile").resolve()),
              "--dump-dom", page.as_uri()], timeout=30, stderr=subprocess.DEVNULL)
        self.assertIn(b"<body>RENDER_OK</body>", raw)
