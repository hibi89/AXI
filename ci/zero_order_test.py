"""Exercise plain prose orders without supplying the solver any answer labels."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from zero_order_cases import PROBLEMS,RISK
from axi.zero_order import answer_order,verify_order
import json


def main():
    failed=[]
    for i,(q,want) in enumerate(PROBLEMS+[(q,None) for q in RISK]):
        args={"draft":{"order":list(reversed(want))}} if want else {}
        result=answer_order(q,**args)
        if "audit" in result:
            assert verify_order(q,result)
        if result.get("value")!=want:
            item=dict(i=i,q=q,expected=want,result=result)
            if "audit" not in result:
                from axi.zero_order_read import read,Hold
                try:
                    read(q)
                except Hold as error:
                    t=error.__traceback__
                    while t:
                        if t.tb_frame.f_code.co_name=="read":
                            frame=t.tb_frame.f_locals
                            item.update(part=frame.get("part"),matched=str(frame.get("matched")),line=t.tb_lineno)
                        t=t.tb_next
            failed.append(item)
            print("R001 "+json.dumps(dict(case="order_mismatch",**item)))
        elif want:
            assert result["audit"]["decision"]=="refuted" and result["audit"]["remaining"]==1
    print("R001 "+json.dumps(dict(case="order_test",required=len(PROBLEMS),guard=len(RISK),wrong=len(failed))))
    if "--strict" in sys.argv:
        assert not failed


if __name__=="__main__":
    main()
