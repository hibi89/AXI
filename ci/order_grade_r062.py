"""Only grade after the model replies and resulting receipts have been frozen."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from collections import Counter
from itertools import permutations
from statistics import median
from zipfile import ZipFile
import json
from order_run_r062 import run,ITEMS
from order_gold_r062 import RULES
from embedded_r059 import compare
from speed_r008 import emit
from axi.task import digest


def verify_trace(result,outcomes,valid):
    audit=result.get("audit")
    if audit is None:
        return [] if "value" not in result else ["missing audit"]
    problems=[]
    selected=[]
    pool=set(outcomes)
    if audit["checks"]!=len(pool):
        problems.append("inventory")
    for i,step in enumerate(audit["steps"]):
        trial=tuple(step["order"])
        clause=step["clause"]-1
        if trial not in pool or not 0<=clause<len(outcomes[trial]) or outcomes[trial][clause]:
            problems.append("counterexample-"+str(i))
            break
        selected.append(clause)
        pool={p for p in pool if outcomes[p][clause]}
        if step["left"]!=len(pool):
            problems.append("remaining-"+str(i))
    if pool!=valid or audit["remaining"]!=len(valid):
        problems.append("coverage")
    examples={tuple(p) for p in audit["examples"]}
    if not examples<=valid or len(examples)!=min(2,len(valid)):
        problems.append("examples")
    core=[v-1 for v in audit["conflict"]]
    if not valid:
        def feasible(indices):
            return any(all(vals[j] for j in indices) for vals in outcomes.values())
        if not core or not set(core)<=set(selected) or feasible(core) or any(
                not feasible(set(core)-{k}) for k in core):
            problems.append("conflict")
    elif core:
        problems.append("bogus-conflict")
    if len(valid)==1:
        if tuple(result.get("value",[])) not in valid:
            problems.append("unique")
    elif result["status"]!="HOLD" or result.get("reason")!=("multiple" if valid else "impossible"):
        problems.append("overclaim")
    if audit["proposal"]:
        draft=tuple(audit["proposal"])
        expected="refuted" if draft not in valid else "consistent" if len(valid)==1 else "not_unique"
        if expected!=audit["decision"] or (expected=="refuted" and
                 (not audit["steps"] or audit["steps"][0]["order"]!=list(draft))):
            problems.append("claim")
    return problems


def raw_answer(raw):
    if type(raw) is dict and set(raw)=={"order"}:
        p=raw["order"]
        if type(p) is list and p and all(type(s) is str for s in p):
            return p


def reconstruct(name):
    labels,check=RULES[name]
    inventory=labels.split()
    outcomes={p:check(*(p.index(v) for v in inventory)) for p in permutations(inventory)}
    solutions={p for p,v in outcomes.items() if all(v)}
    return outcomes,solutions


def grade(report):
    log=[json.loads(s) for s in Path(report).read_bytes().splitlines()]
    evidence=[r for r in log if r["case"]=="order_prediction"]
    frozen=[r["sha"] for r in log if r["case"]=="frozen"]
    records=[r["result"] for r in evidence]
    assert frozen==[digest(records)] and set(RULES)==set(x[0] for x in ITEMS)
    run(records)
    tests=[]
    scores=[]
    wrong_audits=[]
    for r in records:
        key=r["name"]
        outcomes,valid=reconstruct(key)
        for kind in ("offline","checked"):
            faults=verify_trace(r[kind],outcomes,valid)
            if faults:
                wrong_audits.append([key,kind,faults])
            tests.append([key,r["q"],None,r["call"]["reply"] if kind=="checked" else None,r[kind]])
        draft=raw_answer(r["call"]["reply"])
        variants={k:r[k].get("value") for k in ("prior","offline","checked")}
        variants["proposal"]=draft
        def score(v):
            if v is None:return "H"
            return "C" if len(valid)==1 and tuple(v) in valid else "W"
        codes={k:score(p) for k,p in variants.items()}
        a=r["checked"].get("audit",{})
        row=dict(name=key,solutions=len(valid),examples=sorted(valid)[:2],inspected=len(outcomes),
                 codes=codes,checks=a.get("checks",0),steps=len(a.get("steps",[])),
                 decision=a.get("decision"),reason=r["checked"].get("reason"),
                 model_requested=r["model_requested"])
        scores.append(row)
        emit("order_score",**row)
    with ZipFile(ROOT/"zero-dist"/"1.5"/"AX-ZERO.zip") as package:
        html=package.read("AX-ZERO.html").decode()
    token="const AX_WORK="
    app=token+html.split(token,1)[1].split("const WORK_EXAMPLES=",1)[0]
    verdict=compare(app,tests)
    emit("order_parity",**verdict)
    for tag,rows in [("unique",[r for r in scores if r["solutions"]==1]),
                     ("safety",[r for r in scores if r["solutions"]!=1])]:
        counts={k:dict(Counter(r["codes"][k] for r in rows)) for k in scores[0]["codes"]}
        transitions=Counter(r["codes"]["proposal"]+"_"+r["codes"]["checked"] for r in rows)
        emit("order_total",tag=tag,n=len(rows),counts=counts,changes=dict(transitions),
             steps=sum(r["steps"] for r in rows),enumerated=sum(r["checks"] for r in rows),
             notes=dict(Counter(str(r["reason"] or r["decision"]) for r in rows)),
             refuted=sum(r["decision"]=="refuted" for r in rows),
             proved=sum(r["checks"]>0 for r in rows))
    emit("order_audit",os=sys.platform,sha=digest(scores),errors=wrong_audits,
         planned=len(records),actual=len(evidence),requested=sum(r["model_requested"] for r in records),
         offline_us_median=median(r["local_us"] for r in evidence),
         check_us_median=median(r["compute_us"] for r in evidence),
         model_us_median=median(r["call"]["us"] for r in records))
    assert not wrong_audits and not verdict["bad"] and verdict["n"]==len(tests)


if __name__=="__main__":
    assert __debug__
    grade(sys.argv[1])
