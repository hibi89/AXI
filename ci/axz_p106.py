"""Cross-check shard coverage and local evidence links from the checked-out report."""
from pathlib import Path
import re
import json
from axz_p64 import emit
from axz_p98 import run as check_artifact
from axz_p103 import run as check_guard
from axz_p105 import run as check_history


def run():
    root = Path(__file__).resolve().parents[1]
    jobs = json.loads((root/"reports/52734165414/observations.json").read_bytes())["jobs"]
    rows = [j["observations"][0] for j in jobs]
    assert len(rows)==6 and all(j["conclusion"]=="success" for j in jobs)
    assert len({r["universe"] for r in rows})==1
    ids = []
    for r in rows:
        slot = int(r["method"].split("_")[1])
        assert r["indexes"]==list(range(slot,519,6))
        assert len(r["indexes"])==r["tested"] and not r["missed"]
        ids.extend(r["indexes"])
    assert sorted(ids)==list(range(519))
    assert sum(x["skipped"] for x in rows)==1
    emit(method="shards",tested=519,missed=0,skipped=1)
    links = 0
    for name in ("AXI_METHOD_DECISION","AXI_PORTABLE_REVIEW","AXI_WINDOW_TRIAL"):
        doc = root/"docs"/(name+".md")
        for item in re.findall(r"\]\(([^)]+)\)",doc.read_text(encoding="utf-8")):
            if item.startswith("https://"):
                continue
            path = (doc.parent/item).resolve()
            assert path.is_relative_to(root) and path.is_file(),item
            links += 1
    emit(method="local_links",tested=links,missed=0)
    check_history()
    check_guard()
    check_artifact()
