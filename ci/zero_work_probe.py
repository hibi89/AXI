"""Print discovered evidence on development questions. No evaluation helpers."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json
from axi.zero_work_schema import normalize,Hold
from axi.zero_work_read import extract
from zero_work_development import CASES


def development():
    for name,q,data in CASES:
        size=max(map(len,data.values()))
        rows=[{k:v[i%len(v)] for k,v in data.items()} for i in range(size)]
        yield name,q,rows


if __name__=="__main__":
    for name,q,rows in development():
        schema,rows=normalize(rows)
        try:
            info=extract(q,schema,rows)
        except Hold as error:
            info={"reason":str(error)}
        print("R001 "+json.dumps(dict(case="read",name=name,info=info,os=sys.platform)))
