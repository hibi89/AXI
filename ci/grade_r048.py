"""Recreate reference actions in a second process after the package data is fixed."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from zero_domains48 import workloads,quantities
from grade_r045 import check


def score(values,reference):
    counts=Counter("H" if y is None else "C" if y==v else "W"
                   for y,v in zip(values,reference,strict=True))
    return [counts[k] for k in "CWH"]


def main():
    assert __debug__
    raw=(Path(os.environ["RUNNER_TEMP"])/"axi-r048.json").read_bytes()
    digest=sha256(raw).hexdigest()
    assert digest==sys.argv[1]
    records=json.loads(raw)
    groups={"mixed":Counter(),"delayed":Counter()}
    regular=set(range(97))|{n+d for n in (128,256,512,1000,4096,65536,100003,999983)
                            for d in (-1,0,1)}
    for i,(r,(group,ops,q)) in enumerate(zip(records,workloads(),strict=True)):
        assert r["group"]==group and r["id"]==i and r["q"]==q
        x=r["x"]
        assert quantities(i,regular|set(r["extra"]))==x
        assert not set(x)&(set(r["extra"])|regular)
        reference=[check(ops,n) for n in x]
        totals=groups[group]
        totals["count"]+=1
        totals["varying"]+=int(len(set(reference))>1)
        totals["extra"]+=len(r["extra"])
        item=dict(case="control",index=i,group=group,q=q,extra=len(r["extra"]),varying=len(set(reference))>1)
        for label in ("previous","current"):
            result=r[label]
            n=result["witness"]
            if n is not None:
                assert group=="delayed" and n not in x
                assert (n in regular or label=="current" and n in r["extra"])
                assert min(1,n)==n-max(0,n-1)==result["guess"]!=result["actual"]==check(ops,n)
            totals[label+"_confirmed"]+=int(n is not None)
            paths=dict(learned=result["learned"],final=result["final"])
            if group=="delayed":
                paths["trigger"]=result["final"] if n is not None else [min(1,a) for a in x]
            stats={k:score(v,reference) for k,v in paths.items()}
            for method,(correct,wrong,hold) in stats.items():
                prefix=label+"_"+method+"_"
                totals[prefix+"C"]+=correct
                totals[prefix+"W"]+=wrong
                totals[prefix+"H"]+=hold
                totals[prefix+"solved"]+=int(correct==64)
            item[label]=dict(witness=n,**stats)
        print("R001 "+json.dumps(item,sort_keys=True))
    print("R001 "+json.dumps(dict(case="complete",os=sys.platform,sha=digest,groups=groups),sort_keys=True))
    assert len(records)==384
    assert all(r["current_final_C"]==r["count"]*64 for r in groups.values())


if __name__=="__main__":
    main()
