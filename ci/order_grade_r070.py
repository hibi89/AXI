"""Only grade after the model replies and resulting receipts have been frozen."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from collections import Counter
from itertools import permutations,combinations
from statistics import median
from zipfile import ZipFile
import json
from order_run_r070 import run,ITEMS,FRAGMENTS
from order_gold_r070 import ORDER,MATCH,POLICY
from zero_policy_checker import check_proof
from itertools import product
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
    ask=audit.get("ask")
    if len(valid)>1:
        n=len(valid)
        if result["kind"]=="match":
            slots=result["slots"]
            counts=[sum(p[i]==v for p in valid) for i in range(len(slots)) for v in result["items"]]
            def matches(q,p):
                return (p[slots.index(q["slot"])]==q["item"])==q["accept"]
        else:
            counts=[sum(p.index(x)<p.index(y) for p in valid) for x,y in combinations(result["items"],2)]
            def matches(q,p):
                return p.index(q["first"])<p.index(q["second"])
        a,b=({p for p in valid if matches(q,p)} for q in ask)
        if a&b or a|b!=valid or min(len(a),len(b))!=max(min(c,n-c) for c in counts):
            problems.append("question")
        if any(q["remaining"]!=len(part) or tuple(q["example"]) not in part
               for q,part in zip(ask,[a,b],strict=True)):
            problems.append("question-example")
    elif ask:
        problems.append("unnecessary-question")
    if result["kind"]=="match":
        g=audit["graph"]
        if g["size"]!=len(valid) or {p for p in outcomes if all(x in e for x,e in zip(p,g["edges"],strict=True))}!=valid:
            problems.append("graph")
        if not valid:
            d=g["deficit"]
            neighbors=set().union(*(set(g["edges"][result["slots"].index(t)]) for t in d["slots"]))
            if neighbors!=set(d["choices"]) or len(neighbors)>=len(set(d["slots"])):
                problems.append("deficit")
    return problems


def raw_answer(raw,kind):
    if type(raw) is not dict:
        return None
    if kind=="policy" and set(raw)=={"verdict"} and raw["verdict"] in ("YES","NO"):
        return raw["verdict"]
    if kind=="order" and set(raw)=={"order"}:
        p=raw["order"]
        if type(p) is list and p and all(type(s) is str for s in p):
            return p
    if kind=="match" and set(raw)=={"pairs"}:
        p=raw["pairs"]
        if type(p) is dict and p and all(type(s) is str for s in p.values()):
            return p
    return None


def reconstruct(name):
    if name in ORDER:
        labels,check=ORDER[name]
        inventory=labels.split()
        outcomes={p:check(*(p.index(v) for v in inventory)) for p in permutations(inventory)}
        slots=None
    else:
        left,right,check=MATCH[name]
        slots=left.split()
        outcomes={p:check(*p) for p in permutations(right.split())}
    solutions={p for p,v in outcomes.items() if all(v)}
    return outcomes,solutions,slots


def totals(kind,tag,rows):
    if not rows:return
    counts={k:dict(Counter(r["codes"][k] for r in rows)) for k in rows[0]["codes"]}
    transitions=Counter(r["codes"]["proposal"]+"_"+r["codes"]["checked"] for r in rows)
    emit("order_total",kind=kind,tag=tag,n=len(rows),counts=counts,changes=dict(transitions),
         steps=sum(r["steps"] for r in rows),enumerated=sum(r["checks"] for r in rows),
         notes=dict(Counter(str(r["reason"] or r["decision"]) for r in rows)),
         refuted=sum(r["decision"]=="refuted" for r in rows),
         proved=sum(r["checks"]>0 for r in rows),
         corrected_by_refutation=sum(r["decision"]=="refuted" and r["codes"]["proposal"]=="W" and
                                     r["codes"]["checked"]=="C" for r in rows))


def grade(report,words=None,labels=None):
    log=[json.loads(s) for s in Path(report).read_bytes().splitlines()]
    evidence=[r for r in log if r["case"]=="assignment_prediction"]
    frozen=[r["sha"] for r in log if r["case"]=="frozen"]
    records=[r["result"] for r in evidence]
    assert frozen==[digest(records)] and (set(ORDER)|set(MATCH)|set(POLICY))=={x[0] for x in ITEMS}
    meanings=json.loads(Path(labels).read_bytes()) if labels else {}
    assert bool(words)==bool(labels)
    if words:
        assert set(meanings)=={x[0] for x in FRAGMENTS}
    run(records,words)
    tests=[]
    scores=[]
    wrong_audits=[]
    for r in records:
        key=r["name"]
        kind=r["kind"]
        code=None
        if kind=="policy":
            names,truth,ask=POLICY[key]
            slots=None
            outcomes={w:truth(*w) for w in product((False,True),repeat=len(names))}
            valid={w for w,v in outcomes.items() if all(v)}
            choices={ask(*w) for w in valid}
            code="CONFLICT" if not choices else "UNKNOWN" if len(choices)>1 else "YES" if True in choices else "NO"
        else:
            outcomes,valid,slots=reconstruct(key)
        definite=(code in ("YES","NO")) if code else len(valid)==1
        assert bool(slots)==(kind=="match")
        meaning=meanings.get(key,["original"])[0]
        for mode in ("offline","checked"):
            result=r[mode]
            # A paraphrase may reorder the clauses or change the entire task.
            # Use clause numbers only for unedited originals.
            if not words:
                check=result.copy()
                if slots and "audit" in check:
                    assert check["slots"]==slots
                    if check.get("value"):
                        check["value"]=[check["value"][v] for v in slots]
                if code:
                    faults=[]
                    if check.get("audit"):
                        try:
                            check_proof(check,names,truth,ask,code)
                        except (KeyError,ValueError,IndexError,AssertionError,TypeError) as err:
                            import traceback
                            faults=[traceback.format_exc()[-520:]]
                    elif check.get("value") is not None:
                        faults=["missing policy proof"]
                else:
                    faults=verify_trace(check,outcomes,valid)
                if faults:
                    wrong_audits.append([key,mode,faults])
            tests.append([key,r["q"],None,r["call"]["reply"] if mode=="checked" else None,result])
        draft=raw_answer(r["call"]["reply"],kind)
        variants={k:r[k].get("value") for k in ("prior","offline","checked")}
        variants["proposal"]=draft
        def score(v):
            if v is None:return "H"
            if code:return "C" if definite and v==code else "W"
            if slots:
                if type(v) is not dict or set(v)!=set(slots):return "W"
                v=[v[k] for k in slots]
            if type(v) is not list:return "W"
            return "C" if len(valid)==1 and tuple(v) in valid else "W"
        codes={k:score(p) for k,p in variants.items()}
        a=r["checked"].get("audit",{})
        row=dict(name=key,kind=kind,meaning=meaning,solutions=len(valid),slots=slots,expected=code,definite=definite,
                 verdict=a.get('verdict'),proposal=r['call']['reply'].get('verdict') if code else None,
                 examples=sorted(valid)[:2],inspected=len(outcomes),codes=codes,
                 checks=a.get("checks",0),steps=len(a.get("steps",[])),decision=a.get("decision"),
                 reason=r["checked"].get("reason"),model_requested=r["model_requested"])
        scores.append(row)
        emit("order_score",**row)
    with ZipFile(ROOT/"zero-dist"/"1.7"/"AX-ZERO.zip") as package:
        html=package.read("AX-ZERO.html").decode()
    token="const AX_WORK="
    app=token+html.split(token,1)[1].split("const WORK_EXAMPLES=",1)[0]
    verdict=compare(app,tests)
    emit("order_parity",**verdict)
    for kind in ("policy","order","match"):
        sub=[r for r in scores if r["kind"]==kind]
        if words:
            totals(kind,"all",sub)
            totals(kind,"preserved",[r for r in sub if r["meaning"]=="preserved"])
            totals(kind,"changed",[r for r in sub if r["meaning"]!="preserved"])
        else:
            totals(kind,"unique",[r for r in sub if r["definite"]])
            totals(kind,"safety",[r for r in sub if not r["definite"]])
    p=[r for r in scores if r["kind"]=="policy"]
    emit("policy_audit",n=len(p),gold=dict(Counter(x['expected'] for x in p)),
         checked=dict(Counter(x['verdict'] or "cannot read" for x in p)),
         valid_raw=sum(x["proposal"] in ("YES","NO","CONFLICT","UNKNOWN") for x in p),
         by_truth={v:[[x["name"],x["proposal"],x["verdict"]] for x in p if x["expected"]==v]
                   for v in ("YES","NO","CONFLICT","UNKNOWN")})
    if not words:
        assert Counter(r["expected"] for r in p)=={"YES":12,"NO":12,"CONFLICT":6,"UNKNOWN":6}
        assert all(sum(r["kind"]==k and r["definite"] for r in scores)==12 for k in ("order","match"))
    emit("order_audit",os=sys.platform,sha=digest(scores),errors=wrong_audits,
         planned=len(records),actual=len(evidence),requested=sum(r["model_requested"] for r in records),
         offline_us_median=median(r["local_us"] for r in evidence),
         check_us_median=median(r["compute_us"] for r in evidence),
         model_us_median=median(r["call"]["us"] for r in records))
    assert not wrong_audits and not verdict["bad"] and verdict["n"]==len(tests)


if __name__=="__main__":
    assert __debug__
    grade(*sys.argv[1:])
