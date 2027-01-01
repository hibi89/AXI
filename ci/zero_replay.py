"""Reconstruct R030 holdout inputs from public seeds, then verify today's CLI engine."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import parse,digest
from axi.zero import answer,verify_answer
from axi.zero_recheck import variations
from zero_domains30 import TASKS,TEXT,inputs
from grade_r030 import expected,mark


def reconstruct(name,choice):
    fields=TASKS[name][2]
    batch=inputs(name,"probe-030",48,True)
    assert digest(batch)==choice["probes"]
    used=set(map(digest,batch))
    for series in variations(batch,fields).values():
        used.update(map(digest,series))
    pairs=inputs(name,"confirm-030",48,False,used)
    assert digest(pairs)==choice["audit"]["confirm"]
    used.update(map(digest,pairs))
    for series in variations(pairs,fields).values():
        used.update(map(digest,series))
    blind=choice["audit"]["blind"]
    used.update(map(digest,blind["anchors"]+blind["edges"]))
    return inputs(name,"score-030",64,False,used)


def main():
    records=ROOT/"reports"/"53132620877"/(sys.platform+".jsonl")
    data=[parse(row) for row in records.read_bytes().splitlines()]
    tests=0
    for name,template in TEXT.items():
        rows={r["case"]:r for r in data if r.get("name")==name}
        batch=reconstruct(name,rows["choice"])
        assert digest(batch)==rows["grade"]["inputs"]==rows["text"]["inputs"]
        values=[expected(name,x) for x in batch]
        assert rows["text"]["values"]==values
        src=rows["choice"]["routes"]["counter"]
        assert mark(src,batch,values)==rows["grade"]["codes"]["counter"]
        for x,v in zip(batch,values,strict=True):
            question=template.format(**x)
            result=answer(question)
            assert result.get("value")==v and verify_answer(question,result),(question,result)
            tests+=1
    print("R001 "+json.dumps(dict(case="replay",os=sys.platform,run=53132620877,checked=tests)))
    assert tests==512


if __name__=="__main__":
    main()
