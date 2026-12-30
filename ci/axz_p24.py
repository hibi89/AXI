"""Train a compact character n-gram nearest-neighbor model on public examples only."""
from collections import Counter
import json
import math
import unicodedata
from axz_p20 import examples
from axz_p21 import fresh
from axz_p22 import broader, OPTIONS
from axz_p23 import corpus

LABEL = {"REVIEW":"vendor_receipt","NO_CHANGE":"receipt","CHOOSE":"CHOOSE","HOLD":"HOLD"}


def vector(text):
    text = "^"+unicodedata.normalize("NFC",text).replace(" ","")+"$"
    grams = Counter(text[i:i+k] for k in (1,2,3) for i in range(len(text)-k+1))
    length = math.sqrt(sum(c*c for c in grams.values()))
    return {g:c/length for g,c in grams.items()}


def fit():
    return [(vector(t),LABEL[y]) for t,y in examples()+fresh()]


def score(model,text):
    features = vector(text)
    totals = dict.fromkeys(LABEL.values(),0.0)
    for vx,y in model:
        totals[y] = max(totals[y],sum(v*vx.get(k,0) for k,v in features.items()))
    first,second = sorted(totals,key=totals.get,reverse=True)[:2]
    return first,totals[first],totals[first]-totals[second]


def route(text,mode,result):
    known = broader(text)
    if mode=="grammar" or known!="HOLD":
        return known
    first,sim,gap = result
    if mode=="nearest":
        return first
    if mode=="threshold":
        return first if sim>=.65 and gap>=.12 else "HOLD"
    if mode=="question":
        return "CHOOSE" if first!="HOLD" and sim>=.38 and gap>=.04 else "HOLD"
    raise ValueError("mode")


def evaluate(rows):
    model = fit()
    assert {t for t,_ in rows}.isdisjoint({t for t,_ in examples()+fresh()})
    scores = [score(model,t) for t,y in rows]
    for mode in ("grammar","nearest","threshold","question"):
        freq = Counter()
        bad,blocked,avoidable,clarify = [],0,0,0
        for (t,y),s in zip(rows,scores,strict=True):
            pred = route(t,mode,s)
            freq[y+"->"+pred] += 1
            if pred in OPTIONS and pred!=y:
                bad.append([t,pred,y])
            if y in OPTIONS:
                blocked += int(pred=="HOLD")
                clarify += int(pred=="CHOOSE")
            if y=="HOLD" and pred=="CHOOSE":
                avoidable += 1
        print("LAB_RESULT "+json.dumps(dict(method=mode,tested=len(rows),training=len(model),
            missed=len(bad),examples=bad[:2],blocked=blocked,clarify=clarify,
            unnecessary_questions=avoidable,counts=freq),sort_keys=True))


def run():
    evaluate(corpus())
