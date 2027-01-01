"""After the decisions have been sealed, replay them on the frozen package and grade.

Never import this module in speed_r062 or include it in the customer package.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from collections import Counter
from statistics import median
import json,argparse
from cases_r062 import PROBLEMS,BRIEFS,tasks as panel,rows,written
from reference_r062 import expect,witness,draft_matches,draft_value
from speed_r062 import run,from_report,ARMS
from speed_r008 import emit
from axi.task import digest


def symbol(actual,reference):
    if actual is None:
        return "H"
    return "C" if actual==reference else "W"


def inspect_raw(proposal,observed,batch):
    if proposal is None:
        assert observed is None
        return
    chosen=[i for i,r in enumerate(batch,1) if draft_matches(proposal,r)]
    value=draft_value(proposal,batch)
    if value is None:
        assert observed is None
    else:
        assert observed==dict(value=value,selected=chosen)


def grade(records,outputs,work,labels):
    tasks={k for k,_,_ in PROBLEMS}|{k for k,*_ in BRIEFS}
    graded=[]
    assertions=[]
    for rec,(name,q,source,fields) in zip(records,work,strict=True):
        assert rec["name"]==name and rec["request"]==q
        values=outputs[name]
        assert all(len(values[arm])==64 for arm in ARMS)
        if name not in tasks:
            counts={arm:sum(answer is not None for answer in values[arm]) for arm in ARMS}
            emit("guard_case",name=name,answered=counts,reason=rec["policy"].get("reason"))
            assertions.append(counts)
            continue
        batches=[rows(source,fields,i) for i in range(64)]
        truth=[expect(name,b) for b in batches]
        for b,v in zip(batches,values["proposal"],strict=True):
            inspect_raw(rec["proposal"],v,b)
        codes={}
        row_error={}
        wrong={}
        for arm in ARMS:
            code="".join(symbol(a,b) for a,b in zip(values[arm],truth,strict=True))
            codes[arm]=code
            row_error[arm]=sum(a is not None and a["value"]==b["value"] and a["selected"]!=b["selected"]
                               for a,b in zip(values[arm],truth,strict=True))
            if "W" in code:
                i=code.index("W")
                wrong[arm]=dict(i=i,got=values[arm][i],needed=truth[i])
        policy=rec["policy"]
        result=dict(name=name,meaning=labels.get(name,"original"),codes=codes,wrong=wrong,
               value_only=row_error,witness=witness(name,rec),gold=digest(truth),example=truth[0],
               review=policy.get("audit",{}).get("decision"),reason=policy.get("reason"),
               valid_draft=rec["proposal"] is not None,checks=policy.get("audit",{}).get("checks",0))
        graded.append(result)
        emit("score",**result)
    if assertions:
        emit("safety",tasks=len(assertions),tasks_answered={arm:sum(d[arm]>0 for d in assertions) for arm in ARMS},
             total=len(assertions)*64,answered={arm:sum(d[arm] for d in assertions) for arm in ARMS})
    totals("all",graded)
    if labels:
        totals("preserved",[x for x in graded if x["meaning"]=="preserved"])
        totals("changed",[x for x in graded if x["meaning"]!="preserved"])
    else:
        totals("basic",graded[:16])
        totals("multi",graded[16:20])
        totals("extensions",graded[20:])
    for group,include in (("valid",lambda x:x["valid_draft"]),("refuted",lambda x:bool(x["witness"])),
                          ("invalid",lambda x:not x["valid_draft"])):
        totals(group,[x for x in graded if include(x)])
    return graded


def totals(tag,graded):
    if not graded:
        return
    scores={}
    for arm in ARMS:
        by_job=[x["codes"][arm] for x in graded]
        raw="".join(by_job)
        scores[arm]=dict(C=raw.count("C"),W=raw.count("W"),H=raw.count("H"),
            only_value=sum(x["value_only"][arm] for x in graded),
            solved=by_job.count("C"*64),wrong_tasks=sum("W" in s for s in by_job),
            first_C=sum(s[0]=="C" for s in by_job))
    before=[x["codes"]["proposal"] for x in graded]
    after=[x["codes"]["corrected"] for x in graded]
    diff=Counter(k+"_"+v for a,b in zip(before,after) for k,v in zip(a,b))
    counted=[x["witness"] for x in graded if x["witness"]]
    emit("trial_total",tag=tag,tasks=len(graded),n=len(graded)*64,scores=scores,changes=dict(diff),
         checks=sum(x["checks"] for x in graded),witnesses=len(counted),
         confirmed=sum(w["valid"] for w in counted),
         reviews=dict(Counter(str(x["review"] or x["reason"]) for x in graded)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    parser.add_argument("--words",type=Path)
    parser.add_argument("--labels",type=Path)
    args=parser.parse_args()
    assert __debug__
    assert bool(args.words)==bool(args.labels)
    work=list(written(args.words)) if args.words else list(panel())
    labels={}
    if args.labels:
        labels=json.loads(args.labels.read_bytes())
        assert set(labels)=={e[0] for e in work}
        labels={k:v[0] for k,v in labels.items()}
    original=from_report(args.report)
    records,outputs=run(work,original)
    assert digest(records)==digest(original)
    emit("work_replay",sha=digest(records),count=len(records),os=sys.platform)
    results=grade(records,outputs,work,labels)
    evidence=[r for r in map(json.loads,args.report.read_bytes().splitlines()) if r["case"]=="prediction"]
    calls=[c for r in records for c in r["calls"]]
    emit("complete",os=sys.platform,request_set=args.report.as_posix(),sha=digest(results),
         count=len(results),calls=len(calls),tokens=sum(x["tokens"] for x in calls),
         generation_us=sum(x["us"] for x in calls),first_us_median=median(r["calls"][0]["us"] for r in records if r["calls"]),
         offline_prepare_us_median=median(x["local_us"][0] for x in evidence),
         offline_batch64_us_median=median([x["local_us"][1] for x in evidence if x["local_us"][1]>0] or [None]))


if __name__=="__main__":
    main()
