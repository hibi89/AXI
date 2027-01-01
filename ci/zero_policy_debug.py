from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci"),str(ROOT/"tests")]
from test_zero_work_policy import EXAMPLES,RISK
from axi.zero_work import answer
from axi.zero_policy_read import read
from axi.zero_work_schema import Hold
from speed_r008 import emit

if __name__=="__main__":
    mismatch=[]
    for i,(q,expected) in enumerate(EXAMPLES+[(q,None) for q in RISK]):
        r=answer(q)
        est=r.get("audit",{}).get("verdict")
        if (i<len(EXAMPLES) and est!=expected) or (i>=len(EXAMPLES) and r.get("value")):
            item=dict(i=i,q=q,expected=expected,got=est,reason=r.get("reason"),atoms=r.get("atoms"))
            try:
                read(q)
            except Hold as e:
                t=e.__traceback__
                while t:
                    if t.tb_frame.f_code.co_name in ("literal","read","clean_part"):
                        fr=t.tb_frame.f_locals
                        item[t.tb_frame.f_code.co_name]=[t.tb_lineno,fr.get("s"),fr.get("mode"),fr.get("word")]
                    t=t.tb_next
            mismatch.append(item)
    emit("policy_dev",count=len(EXAMPLES),guard=len(RISK),mismatch=mismatch)
    if "--strict" in sys.argv:
        assert not mismatch
