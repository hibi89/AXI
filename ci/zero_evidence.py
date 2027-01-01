"""Rebuild every frozen research payload from the portable public JSONL logs.

No model server, downloads or credentials. Run from the root with Python 3.11+.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import digest,parse
from axi.zero import answer,verify_answer
from axi.zero_active import predict
from axi.zero_lab import compile_trial
from zero_domains34 import TEMPLATES as MATERIALS,rows as material_rows
from zero_domains35 import TEMPLATES as COUNTS,rows as count_rows
from speed_r037 import batch as old_batch
from speed_r038 import batch as new_batch

RUNS={30:53132620877,32:53134638427,34:53135243168,35:53136089418,37:53136803732,38:53137150423}


def reconstruct(version,os):
    data=ROOT/"reports"/str(RUNS[version])/(os+".jsonl")
    rows=[parse(row) for row in data.read_bytes().splitlines()]
    source="learn" if version>=37 else "choice"
    payload={}
    for row in rows:
        if row["case"]!=source:
            continue
        name=row["name"]
        d={k:v for k,v in row.items() if k!="case"}
        if version>=37:
            del d["name"],d["ms"]
        if version==30:
            del d["name"]
            text=next(x for x in rows if x.get("name")==name and x["case"]=="text")
            d["text"]={k:v for k,v in text.items() if k not in ("name","case")}
            d["text"]["times"]=list(map(float,d["text"]["times"]))
        if version in (32,34,35):
            for call in d["calls"]:
                call["ms"]=float(call["ms"])
            if version==35:
                d["direct_call"]["ms"]=float(d["direct_call"]["ms"])
        payload[name]=d
    start=next(r for r in rows if r["case"]=="frozen")
    end=next(r for r in rows if r["case"]=="complete")
    assert start["tasks"]==len(payload)
    assert start["sha"]==end["sha"]==digest(payload),(version,os,digest(payload),start["sha"])
    return payload


def check_model(payload):
    shared=0
    for name,entry in payload.items():
        raw=entry["lab"]["model_candidates"]
        fresh=answer(entry["question"],formulas=raw)
        assert verify_answer(entry["question"],fresh)
        lab=fresh["lab"]
        for key in ("shared_cases","unanimous_cases","tested","microcases","predictions","shared"):
            assert lab[key]==entry["lab"][key],(name,key)
        shared+=int(lab["shared"] is not None)
    return shared


def replay(payload,counts):
    total=0
    for name,entry in payload.items():
        start=material_rows(name)[0]
        q=MATERIALS[name].format(*start)
        current=answer(q,lab=True)
        assert current["lab"]["active"]==entry["program"]
        for group,select in [("old",old_batch),("fresh",new_batch)]:
            items=select(name)
            ref=entry["values"][group]
            assert digest(items)==ref["inputs"]
            assert [predict(entry["program"],x) for x in items]==ref["outputs"]["active"]
            for i in (0,32):
                checked=answer(q,vary=items[i:i+32])
                assert [r["value"] for r in checked["variations"]]==ref["outputs"]["checked"][i:i+32]
                assert all(r["method"]=="reconstructed" for r in checked["variations"])
            total+=len(items)
    for name,text in COUNTS.items():
        q=text.format(*count_rows(name)[0])
        ref=counts[name]
        cases=old_batch(name)
        assert digest(cases)==ref["inputs"]
        p=compile_trial(ref["learned"]["formula"],len(cases[0]))
        assert [p(x) for x in cases]==ref["values"]["induced"]
        for i in (0,32):
            checked=answer(q,vary=cases[i:i+32])
            assert [r["value"] for r in checked["variations"]]==ref["values"]["certified"][i:i+32]
            assert all(r["method"]=="induced" for r in checked["variations"])
        total+=len(cases)
    return total


def main():
    assert __debug__
    for os in ("linux","win32"):
        payloads={v:reconstruct(v,os) for v in RUNS}
        shared=sum(check_model(payloads[v]) for v in (32,34,35))
        total=replay(payloads[38],payloads[37])
        assert total==2560
        print("R001 "+json.dumps(dict(case="frozen-check",source=os,os=sys.platform,documents=len(payloads),
              model_questions=32,shared=shared,batch_checks=total)))


if __name__=="__main__":
    main()
