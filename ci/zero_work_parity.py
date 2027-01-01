"""Run the same synthetic requests in Python and in the browser code."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json
from tempfile import TemporaryDirectory
import subprocess
from axi.zero_work import answer,verify
from zero_work_probe import development
from zero_work_cases import ROWS,VALID,UNSAFE
from zero_work_details import EXAMPLES

sys.path.insert(0,str(ROOT/"packaging"))
from zero_work_build import web_engine

CHECK_JS=r"""
const core=createWork(AX_WORK);
const cases=JSON.parse(require("fs").readFileSync(0,"utf8"));
const assert=require("node:assert/strict");
let bad=0,examples=[];
for(const [q,rows,draft,expected] of cases){
  const {result}=core.run(q,rows,draft);
  try{ assert.deepStrictEqual(result,expected); }
  catch(e){bad++;if(examples.length<5)examples.push([q,e.message.slice(0,400)]);}
}
console.log(JSON.stringify({bad,examples,total:cases.length}));
"""


def development_rows():
    raw=ROOT/"reports"/"53157223647"/"linux.jsonl"
    drafts={r["name"]:r["call"]["reply"] for r in map(json.loads,raw.read_bytes().splitlines()) if r["case"]=="draft"}
    for name,q,rows in development():
        yield q,rows,drafts[name]
        yield q,rows,None
    for q in EXAMPLES:
        yield q,None,None
    for q,_,_ in VALID:
        yield q,ROWS,None
    for q in UNSAFE:
        yield q,ROWS,None
    for name in ("상담","구역","재고","설비"):
        for suffix in ("이상","이하","초과","미만","보다 큰","보다 적은"):
            for marker in (0,1,19,110,1_000_000_000):
                for mode in ("건수","비용 합계","비용 최댓값","해당 행 목록"):
                    sample=[{name:k,"비용":v} for k,v in [(0,0),(1,6),(17,9),(110,31),(10**9,21)]]
                    draft=dict(mode="sum",target="비용",all=[[name,">=",marker]],any=[],exclude=[])
                    yield f"{name}이 {marker} {suffix}인 {mode}",sample,draft
    yield "여기서 반짝은 지연이 15분 초과인 경우를 말해. 반짝 중에서 종료는 빼고 몇 건이야?",[{"지연":"16분","상태":"접수"},{"지연":"18분","상태":"종료"}],None
    for q in ("손님 수를 알려줘","전체 금액 합계","전체 금액을 더해줘."):
        for raw in ["금액\n-8","금액,구분\n3원,가\n,나","금액(원)\n3\n7","금액\n3\n7","금액\n3초\n2분",
                    "금액\n03","금액\n1,500","금액\n","구분,금액\n테스트,1200원","검사,검사\n1,2"]:
            yield q,raw,None


def compare(rows,body):
    checks=[]
    for q,data,draft in rows:
        expected=answer(q,data,draft=draft)
        if expected["status"]=="SOLVED":
            assert verify(q,data,expected,draft=draft)
        checks.append((q,data,draft,expected))
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/"check.cjs"
        file.write_text(body+CHECK_JS,encoding="utf-8")
        proc=subprocess.run(["node",str(file)],cwd=tmp,text=True,input=json.dumps(checks),timeout=90,
                            capture_output=True,encoding="utf-8")
        if proc.returncode:
            print(proc.stderr[-1700:])
            raise RuntimeError("JS test failed")
        verdict=json.loads(proc.stdout)
    solved=sum(v["status"]=="SOLVED" for *_,v in checks)
    print("R001 "+json.dumps(dict(case="parity",os=sys.platform,solved=solved,hold=len(checks)-solved,**verdict)))
    assert verdict["total"]==len(checks) and not verdict["bad"]


if __name__=="__main__":
    assert __debug__
    compare(development_rows(),web_engine())
