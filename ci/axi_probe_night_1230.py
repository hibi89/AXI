"""Bounded public synthetic experiment. Never save a draft or modify the MVP."""
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import project_a as project
from axi.lesson_bridge import infer_identity

END = datetime(2026, 12, 30, 15, tzinfo=timezone.utc)
POLICIES = {"receipt": project.BASE, "vendor_receipt": project.TARGET}


def check_time():
    if datetime.now(timezone.utc) >= END:
        raise SystemExit("expired")


def suites(n, reverse=False):
    a, b, z = ["x","u",n], ["y","u",n], ["x","v",0]
    other, conflict = ["y","u",n+4], ["x","u",n+4]
    negative = ["z","w",-n+1]
    groups = dict(triple=[[a,z,a,b,negative],[a,other],[a,z,conflict]],
                  full=[[a,a,z],[a,b],[a,other],[a,conflict]],
                one=[[a,b]], pair=[[a,a,z,b],[a,conflict]])


    if reverse:
        return {name:[p[::-1] for p in probes] for name,probes in groups.items()}
    return groups


def oracle(rows, policy, defect):
    if defect == "cross_diff" and any(v != w and r == s and c != d
            for v,r,c in rows for w,s,d in rows):
        policy = "vendor_receipt" if policy == "receipt" else "receipt"
    seen = {}
    for i, (v,r,c) in enumerate(rows):
        if defect == "drop_negative" and c < 0:
            continue
        if defect == "drop_zero" and c == 0:
            continue
        key = r if policy == "receipt" else (v,r)
        if defect == "count_twice":
            key = (key,i)
        if key in seen and c != seen[key]:
            if defect == "gap" and i > 0 and rows[i-1][1] != r:
                continue
            if defect == "first_wins":
                continue
            return ["HOLD",None,None]
        seen[key] = c
    return ["OK",sum(seen.values()),len(seen)]


def infer(probes, run):
    obs = []
    for rows in probes:
        status,total,count = run(rows)
        obs.append(dict(rows=[dict(vendor=v,receipt=r,cents=c) for v,r,c in rows],
                        observed=dict(status=status,total_cents=total,count=count)))
    return infer_identity(obs)


def measure(name, seed, defects):
    fresh = seed == 1231
    probes = suites(1017 if fresh else 17, fresh)[name]
    hits, misses, elapsed = [], {}, 0
    for policy, files in POLICIES.items():
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for path, data in files.items():
                project.put(folder/path, data)

            def run(rows):
                check_time()
                outcome = project.trial(folder, rows)
                assert outcome == oracle(rows, policy, None)
                return outcome

            start = perf_counter()
            result = infer(probes, run)
            elapsed += perf_counter() - start
            assert result["status"] == "DRAFT" and result["identity"] == policy
            hits.append(policy)
            assert project.snapshot(folder) == files
        rng = random.Random(seed)
        domain = range(1025,2000) if fresh else range(25,1000)
        for index,n in enumerate(rng.sample(domain,16)):
            check_time()
            group = suites(n, fresh and index % 2 == 0)[name]
            clean = infer(group, lambda rows: oracle(rows,policy,None))
            assert clean["status"] == "DRAFT" and clean["identity"] == policy
            for defect in defects:
                result = infer(group, lambda rows: oracle(rows,policy,defect))
                if result["status"] != "HOLD":
                    key = policy + "/" + defect
                    misses[key] = misses.get(key,0) + 1
    return dict(name=name, probes=len(probes), rows=sum(map(len,probes)), csv=hits,
                ms_for_both=round(elapsed*1000), seed=seed, clean=32,
                mutants=32*len(defects), unsafe=sum(misses.values()), details=misses)


if __name__ == "__main__":
    check_time()
    phase = json.loads((HERE/"night_1230_batch.json").read_text())["phase"]
    assert phase == "challenge"
    base = ["drop_zero","count_twice","first_wins","cross_diff"]
    for seed, faults in [(1230,base),(1231,base+["drop_negative","gap"])]:
        for name in ("full","triple"):
            result = measure(name,seed,faults)
            print("NIGHT_RESULT " + json.dumps(result,sort_keys=True),flush=True)
            if name == "triple":
                assert result["unsafe"] == 0
