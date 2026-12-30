"""Evaluate a separate, explicitly supplied policy constraint on frozen probes."""
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from axz_p04 import FAULTS, POLICIES, observed, pool, settle, train
import project_a as project
from axi.lesson_bridge import infer_identity


def constrain(draft, expected):
    if draft["status"] != "DRAFT":
        return draft["status"]
    if type(expected) is not str or expected not in POLICIES:
        return "CHOOSE"
    return "DRAFT" if draft["identity"] == expected else "HOLD"


def reference(probes, policy):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for path,text in POLICIES[policy].items():
            project.put(folder/path,text)
        samples = []
        for rows in probes:
            status,total,count = project.trial(folder,rows)
            assert (status,total,count) == settle(rows,policy)
            samples.append(dict(rows=[dict(vendor=v,receipt=r,cents=c) for v,r,c in rows],
                                observed=dict(status=status,total_cents=total,count=count)))
        assert project.snapshot(folder) == POLICIES[policy]
        return infer_identity(samples)


def run():
    probes = train()
    previous = json.loads((Path(__file__).resolve().parents[1]/"reports"/"52707377089"/
                           "observations.json").read_text())
    assert probes == previous["jobs"][0]["observations"][2]["probes"]
    fresh = list(pool(4301,512))
    # Different vendors, receipts and cents than either earlier round.
    fresh = [[["V"+v,"R"+r,c*10000] for v,r,c in rows] for rows in fresh]
    for policy in POLICIES:
        draft = reference(probes,policy)
        other = next(p for p in POLICIES if p!=policy)
        assert constrain(draft,policy) == "DRAFT"
        assert constrain(draft,other) == "HOLD"
        for unknown in (None, "", "auto", 1, [], {}):
            assert constrain(draft,unknown) == "CHOOSE"
        for size in (1,2,3):
            cases, excluded, before, after, wrong = 0,0,[],[],[]
            for faults in combinations(FAULTS,size):
                if not any(settle(r,policy,faults)!=settle(r,policy) for r in fresh):
                    excluded += 1
                    continue
                cases += 1
                raw = observed(probes,policy,faults)
                if raw["status"] != "HOLD":
                    before.append(faults)
                if constrain(raw,policy) != "HOLD":
                    after.append(faults)
                if constrain(raw,other) == "DRAFT":
                    wrong.append(faults)
            print("LAB_RESULT "+json.dumps(dict(method=policy+str(size),tested=cases,
                  missed=len(after),remaining=after,excluded=excluded,before=before,
                  stale_policy_allowed=wrong,clean=draft["identity"]),sort_keys=True))
