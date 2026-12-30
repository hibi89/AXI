"""Budgeted extra queries with distinct, pre-existing example and scoring sets."""
from itertools import product
from random import Random
from axz_p109 import checked,emit,fitness,digest
from discovery_edits import search
from discovery_corpus import properties,transfer
from discovery_questions import refine


def fixture(group,seed=11301):
    work,judge = checked(group)
    source = properties() if group=="properties" else transfer()
    records = {}
    for (key,t),(name,_,_,_,domains,fn) in zip(work,source):
        assert name==key
        blocked = {digest(x) for x,y in t["examples"]+judge[key]}
        inputs = []
        choices = list(product(*domains))
        Random(seed+sum(key.encode())).shuffle(choices)
        for values in choices:
            x = dict(zip(t["inputs"],values))
            h = digest(x)
            if h in blocked:
                continue
            inputs.append(x)
            blocked.add(h)
            if len(inputs)==32:
                break
        assert len(inputs)==32
        def query(x,f=fn,names=t["inputs"]):
            return f(*(x[k] for k in names))
        records[key] = (t,inputs,query,judge[key])
    return records


def run():
    for group in ("properties","transfer"):
        data = fixture(group)
        pools = {k:[e for kind,e in search(t,True)[1]] for k,(t,_,_,_) in data.items()}
        for method,limit in [("random",0),("random",1),("short",1),("split",1),("split",2),("random",2)]:
            results = []
            for key,(t,inputs,query,test) in data.items():
                kept,asked = refine(pools[key],inputs,query,limit,method)
                expr = kept[0] if kept else None
                marks = fitness(expr,test)
                results.append([key,len(pools[key]),len(kept),len(asked),marks,digest(asked)])
            emit(method=group+"_"+method+str(limit),tested=len(data),
                 missed=sum(x[4]!=60 for x in results),calls=0,queries=sum(x[3] for x in results),
                 false_accept=sum(bool(x[2]) and x[4]!=60 for x in results),
                 held=sum(not x[2] for x in results),
                 columns="project,initial,remaining,questions,checks_passed,question_sha",rows=results)
