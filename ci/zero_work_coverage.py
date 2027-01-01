from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify
from axi.zero_work_schema import normalize,Hold
from axi.zero_work_read import extract
from zero_work_cases import ROWS,VALID,UNSAFE
import json


def probe():
    bad=0
    miss=0
    for i,(q,ref,selected) in enumerate(VALID+[(q,None,[]) for q in UNSAFE]):
        result=answer(q,ROWS)
        solved=result["status"]=="SOLVED"
        ok=(solved and result["value"]==ref and result["selected"]==selected) if ref is not None else not solved
        if solved:
            assert verify(q,ROWS,result)
        if not ok:
            bad+=int(solved)
            miss+=int(not solved)
            line=None
            if not solved:
                try:
                    extract(q,*normalize(ROWS))
                except Hold as err:
                    t=err.__traceback__
                    while t:
                        if t.tb_frame.f_code.co_name=="extract":
                            line=[t.tb_lineno,t.tb_frame.f_locals.get("residual")]
                        t=t.tb_next
            print("R001 "+json.dumps(dict(case="problem",i=i,q=q,expected=ref,actual=result.get("value"),
                       guide=result.get("guide"),reason=result.get("reason"),line=line)))
    print("R001 "+json.dumps(dict(case="complete",os=sys.platform,invalid_answers=bad,unneeded_holds=miss,valid=len(VALID),unsafe=len(UNSAFE))))
    if "--strict" in sys.argv:
        assert not bad and not miss


if __name__=="__main__":
    probe()
