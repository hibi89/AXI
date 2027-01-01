"""Freeze outputs before independent scoring. Both archives are fixed bytes."""
import json
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from speed_r042 import archive
from speed_r045 import DIST as OLD,ZIP as OLD_ID
from speed_r049 import DIST,ZIP
from zero_domains48 import workloads,quantities

# Fixed 1.2 browser implementation, using the code shipped in the same ZIP.
NODE=r"""
const rows=JSON.parse(require("fs").readFileSync(0,"utf8"));
const engine=createZero(AX_DATA),lab=counterLab(engine);
let n=0;
const assert=require("node:assert/strict");
for(const row of rows) {
  const out=engine.answer(row.q);
  const record=lab.run(out,row.forms);
  assert.equal(record.boundary_probes,row.extra.length);
  const old=Array.from({length:97},(_,i)=>[[i]]);
  for(const n of [128,256,512,1000,4096,65536,100003,999983]){
    for(const d of [-1,0,1])old.push([[n+d]]);
  }
  assert.deepEqual(reversePoints(out.plan.steps,old),row.extra);
  assert.deepEqual(record.sequence,row.current.sequence);
  assert.deepEqual(record.shared?.x?.[0]??null,row.current.witness);
  for(let i=0;i<row.x.length;i++){
    const plan={...out.plan,x:[row.x[i]]};
    const check=engine.solve(plan);
    assert.equal(check.value,row.current.final[i]);
    assert.ok(engine.verify(plan,check));
    n++;
  }
}
console.log(JSON.stringify({verified:n}));
"""


def run(model,question,inputs,forms):
    zero,_=model
    values=[]
    methods=[]
    for phase in (0,32):
        result=zero.answer(question,formulas=forms,vary=[(a,) for a in inputs[phase:phase+32]])
        assert zero.verify_answer(question,result)
        assert result["status"]=="SOLVED"
        batch=result["lab"]
        values.extend(r["value"] for r in result["variations"])
        methods.extend(r["method"] for r in result["variations"])
    joint=batch["shared"]
    witness=joint["stock"]["시작 수량"] if joint else None
    if joint:
        assert joint["candidates"]==[1,2]
    from axi.zero_process import extrapolate
    line=batch["sequence"]
    y=[extrapolate(line,n) if line["status"]=="checked" else None for n in inputs]
    return dict(final=values,methods=methods,witness=witness,
                sequence=line,learned=y,guess=joint["predicted"] if joint else None,
                actual=joint["actual"] if joint else None)


def main():
    assert __debug__
    cases=list(workloads())
    assert len({q for _,_,q in cases})==384
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        exe=root/"latest"
        exe.mkdir()
        latest=archive(exe,DIST,ZIP)
        from axi.zero_process import reverse_points,line_points
        from axi.task import canonical,digest
        records=[]
        for i,(group,ops,q) in enumerate(cases):
            plan=latest[0].parse_question(q)[0]
            extra=reverse_points(plan.steps)
            exclude=set(extra+line_points())
            x=quantities(i,exclude)
            assert len(set(x))==64 and not set(x)&exclude
            forms=[] if group=="mixed" else ["min(1,a)","a-max(0,a-1)"]
            result=run(latest,q,x,forms)
            records.append(dict(id=i,group=group,q=q,x=x,forms=forms,extra=extra,current=result))
        with ZipFile(DIST) as z:
            html=z.read("AX-ZERO.html").decode()
        script=root/"verify.cjs"
        script.write_text(html.split("<script>")[1].split("</script>")[0]+NODE,encoding="utf8")
        proc=subprocess.run(["node",str(script)],cwd=root,input=canonical(records),text=True,
                            encoding="utf8",capture_output=True,timeout=180)
        assert proc.returncode==0,proc.stderr[:1100]
        assert json.loads(proc.stdout)==dict(verified=24576)
        old=root/"earlier"
        old.mkdir()
        previous=archive(old,OLD,OLD_ID)
        for record in records:
            record["previous"]=run(previous,record["q"],record["x"],record["forms"])
        path=Path(os.environ["RUNNER_TEMP"])/"axi-r048.json"
        with path.open("xb") as f:
            f.write(canonical(records).encode())
        stamp=digest(records)
        print("R001 "+canonical(dict(case="frozen",os=sys.platform,sha=stamp,zip=ZIP,
                                       old=OLD_ID,browser=24576,tasks=len(records))))
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
            f.write("fingerprint="+stamp+"\n")


if __name__=="__main__":
    main()
