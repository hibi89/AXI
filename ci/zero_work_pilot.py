"""Inspect actual development drafts from the prior hosted trial with the new learner."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify,Session
from axi.zero_work_schema import normalize
from axi.zero_work_read import extract
from zero_work_probe import development
import json,traceback


def check():
    saved=ROOT/"reports"/"53157223647"/"linux.jsonl"
    drafts={r["name"]:r["call"]["reply"] for r in map(json.loads,saved.read_bytes().splitlines()) if r["case"]=="draft"}
    for name,q,rows in development():
        draft=drafts[name]
        result=answer(q,rows,draft=draft)
        if result["status"]=="SOLVED":
            assert verify(q,rows,result,draft=draft)
            assert verify(q,rows,result)
            info=result["guide"]
            item={k:result["audit"][k] for k in ("checks","decision","counterexample","refinements","program")}
        else:
            try:
                Session(q,rows,draft=draft)
            except ValueError as e:
                tb=traceback.extract_tb(e.__traceback__)[-2]
                item={"error":str(e),"line":tb.lineno,"source":tb.line}
                t=e.__traceback__
                while t:
                    if "residual" in t.tb_frame.f_locals:
                        item["residual"]=t.tb_frame.f_locals["residual"]
                    t=t.tb_next
            info=None
        print("R001 "+json.dumps(dict(case="test",name=name,info=info,item=item,os=sys.platform)))


if __name__=="__main__":
    check()
