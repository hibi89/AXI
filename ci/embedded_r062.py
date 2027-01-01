"""Check every fresh invocation of the embedded browser engine, not just API reuse."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
import json,subprocess,hashlib
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter
from speed_r042 import archive
from cases_r062 import tasks as panel,inputs,written,BRIEFS
from speed_r062 import NEW,from_report,compact
from reference_r062 import expect
from cases_r062 import rows,PROBLEMS


def compare(app,expected):
    js=r"""
const fs=require("node:fs"),assert=require("node:assert/strict");
const core=createWork(AX_WORK),changes=[];
const data=JSON.parse(fs.readFileSync(0,"utf8"));
for(const [name,q,raw,model,expect] of data){
  const {result}=core.run(q,raw,model);
  try{assert.deepStrictEqual(result,expect);}
  catch(error){changes.push({name,q,diff:error.message.slice(0,540)});}
}
console.log(JSON.stringify({n:data.length,bad:changes.length,examples:changes.slice(0,4)}));
"""
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"offline.cjs"
        path.write_text(app+js,encoding="utf8")
        result=subprocess.run(["node",str(path)],input=json.dumps(expected).encode(),capture_output=True,
                              cwd=tmp,timeout=120)
        if result.returncode:
            print(result.stderr[-640:])
            raise AssertionError("embedded engine")
        return json.loads(result.stdout)


def check(app,requests,records):
    from axi.zero_work import answer,verify
    from axi.task import digest
    cases=[]
    totals=[Counter(),Counter()]
    new_answers=[]
    tasks={n for n,q,f in PROBLEMS}|{n for n,*_ in BRIEFS}
    for rec,(name,q,source,fields) in zip(records,requests,strict=True):
        assert rec["name"]==name and rec["request"]==q
        batch_results=[[],[]]
        profile,tables=inputs(source,fields)
        for i,data in enumerate(tables):
            if name in tasks:
                gold=expect(name,rows(source,fields,i))
            for kind,proposal in enumerate((None,rec["calls"][0]["reply"] if rec["calls"] else None)):
                got=answer(q,data,draft=proposal)
                if got["status"]=="SOLVED":
                    assert verify(q,data,got,draft=proposal)
                reduced=compact(got)
                batch_results[kind].append(reduced)
                tag=("C" if reduced==gold else "W") if name in tasks and reduced is not None else (
                     "H" if name in tasks else ("safety_answered" if reduced is not None else "safety_held"))
                totals[kind][tag]+=1
                cases.append((name,q,data,proposal,got))
        for kind,label in enumerate(("offline","corrected")):
            if digest(batch_results[kind])!=rec["outputs"][label]:
                new_answers.append([name,label])
    verdict=compare(app,cases)
    print("R001 "+json.dumps(dict(case="embedded",os=sys.platform,counts=totals,changed_on_reread=new_answers,**verdict)))
    assert not verdict["bad"] and len(cases)==verdict["n"]


def main(report,rewording=None):
    requests=list(panel()) if not rewording else list(written(rewording))
    dist=ROOT/"zero-dist"/"1.5"/"AX-ZERO.zip"
    assert hashlib.sha256(dist.read_bytes()).hexdigest()==NEW
    with ZipFile(dist) as z:
        html=z.read("AX-ZERO.html").decode()
    word="const AX_WORK="
    app=word+html.split(word,1)[1].split("const WORK_EXAMPLES=",1)[0]
    with TemporaryDirectory() as tmp:
        archive(Path(tmp),dist,NEW)
        check(app,requests,from_report(report))


if __name__=="__main__":
    assert __debug__
    main(*sys.argv[1:])
