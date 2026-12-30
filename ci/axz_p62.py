"""Exploratory local CPU routing experiment. No submitted output is executed."""
from collections import Counter
import json
import random
import sys
from time import monotonic
from pathlib import Path
from axi.task import digest
from axz_p61 import runtime,generate,WEIGHTS
from axz_p26 import strict

LABELS = dict(vendor_receipt="A",receipt="B",CHOOSE="C",HOLD="D")
PROMPT = """정산 프로그램의 요청을 분류해. 한 글자 A, B, C, D만 답해.
A 거래처별로 전표 번호를 구분한다.
B 거래처와 상관없이 전표 번호만 비교한다.
C 중복 기준이 모호해서 물어야 한다.
D 다른 작업, 부정, 추가 조건이 있어서 중단한다.
요청: {text}
답:"""


def suite():
    rows = []
    for v in ("거래처","업체","공급사"):
        for r in ("전표","증빙"):
            rows += [(f"{v}별로 {r}번호를 따로 세 주십시오.","A"),
                     (f"{r} 번호가 같아도 {v}가 다르면 나눠서 계산해 주세요.","A"),
                     (f"{v} 구분 없이 {r}번호가 같으면 한 건으로 세 주십시오.","B"),
                     (f"{v}가 어디든 {r} 번호만 같으면 합산하지 말고 한 번만 세 줘","B"),
                     (f"{v}의 {r} 중복을 정리해 줘","C"),
                     (f"{r}가 겹치는 {v} 자료 좀 정리해 줘","C"),
                     (f"{v}마다 {r} 번호를 따로 세지 마세요","D"),
                     (f"{v}마다 {r} 번호를 따로 세 줘. 결과는 이메일로 보내 줘","D")]
    assert len(rows)==len(set(t for t,y in rows))==48
    return rows


def infer(text,mode):
    if mode!="model":
        pred = LABELS[strict(text)]
        if pred!="D" or mode=="rules":
            return pred,None
    value,timing = generate(PROMPT.format(text=text),4)
    label = value if value in ("A","B","C","D") else "?"
    if mode=="question":
        label = "C" if label in ("A","B","C") else "D"
    return label,timing


def usage(pid):
    return int(next(x for x in Path("/proc",str(pid),"status").read_text().splitlines()
                    if x.startswith("VmHWM:")).split()[1])


def evaluate(rows,modes,fn,child):
    inputs = [s for s,_ in rows]
    order = list(range(len(inputs)))
    random.Random(6201).shuffle(order)
    results = {m:{} for m in modes}
    for pos,i in enumerate(order):
        k = pos%len(modes)
        for mode in modes[k:]+modes[:k]:
            start = monotonic()
            label,meter = fn(inputs[i],mode)
            elapsed = round((monotonic()-start)*1000,3)
            results[mode][i] = (label,meter,elapsed)
    for mode in modes:
        outputs = results[mode]
        counts = Counter(y+outputs[i][0] for i,(_,y) in enumerate(rows))
        wrong = sum(v for k,v in counts.items() if k[0]!=k[1] and k[1] in "AB")
        meters = [m for _,m,_ in outputs.values() if m is not None]
        totals = {k:sum(m[k] for m in meters) if all(k in m for m in meters) else None
                  for k in ("prompt_n","predicted_n")}
        print("LAB_RESULT "+json.dumps(dict(method=mode,tested=len(rows),missed=wrong,
              correct=sum(v for k,v in counts.items() if k[0]==k[1]),counts=counts,calls=len(meters),
              elapsed_ms=round(sum(x[2] for x in outputs.values()),2),tokens=totals,
              input_digest=digest(inputs),predictions="".join(outputs[i][0] for i in range(len(rows))),
              shared_server_peak_kib=usage(child.pid)),sort_keys=True),flush=True)


def run():
    if sys.platform!="linux":
        print('LAB_RESULT {"method":"windows_not_run","tested":0,"missed":0}')
        return
    with runtime() as (child,ms):
        evaluate(suite(),["model","rules","hybrid","question"],infer,child)
