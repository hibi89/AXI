"""Post-R042 replay against the pre-existing external reference."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero import answer,verify_answer
from zero_domains42 import ALL,OTHER,rows
from grade_r042 import expected


def main():
    assert __debug__
    for name,template in ALL.items():
        start,*batch=rows(name)
        question=template.format(*start)
        assert answer(question)["status"]=="SOLVED",(name,answer(question))
        correct=held=wrong=0
        for i in (0,32):
            varied=answer(question,vary=batch[i:i+32])
            assert verify_answer(question,varied),name
            for x,record in zip(batch[i:i+32],varied["variations"],strict=True):
                q=template.format(*x)
                result=answer(q)
                truth=expected(name,x)
                if result["status"]!="SOLVED":
                    held+=1
                elif truth!=result["value"] or record["value"]!=truth:
                    wrong+=1
                else:
                    assert verify_answer(q,result)
                    correct+=1
        print("R001 "+json.dumps(dict(case="r042_replay",os=sys.platform,name=name,
            group="outside" if name in OTHER else "kits",correct=correct,wrong=wrong,hold=held)))
        assert correct==64,name


if __name__=="__main__":
    main()
