"""R045. Generate programs after the ZIP was fixed. No reference results here."""
import json
from pathlib import Path
from random import Random
import os
import sys
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from speed_r042 import archive
ZIP="edfce78c7cfea81786307914331ee1436046bdde5fdec7d2e4197f656fa6430e"
DIST=ROOT/"zero-dist"/"1.1.1"/"AX-ZERO.zip"

BAD=[
    "흐름: 1 | 근무 3 2 | 대기 0",
    "흐름: 10 | 포장 0",
    "흐름: 1 | 화면 1 1",
    "흐름: 5 | 회사 18",
    "흐름: 7 | 회전 4 7",
    "흐름: 112 | 대진 1",
    "흐름: 9 | 보충 3 1 1201",
    "흐름: 5 | 대기 6 | 보충 5 1 900 | 보충 3 1 301",
    "흐름: 12 | 포장 2 | 포장 5 단 월요일 제외",
    "흐름: 35 | 포장 5 | 대기 4 |",
    "흐름: 2 | 포장 2 후 폐기",
    "흐름: 99 | 회전 5 1 | 대진 5 | 대진 3 | 대진 3 | 대진 5 | 포장 4 | 포장 1",
    "흐름: 4 | 포장 -3",
    "흐름: 700 | 근무 5 -3",
    "흐름: 1000000000001 | 회전 7 1",
    "흐름: 35 | 보충 1 2 1 | 포장 1000001",
]


def scenarios():
    rng=Random(8605328)
    seen=set()
    # The Qwen panel and the examples contain no parameterized chains matching
    # these initial signatures. Every chain contains two to six operations.
    from zero_domains44 import TEMPLATES
    exclude={q.split(" | ",1)[1] for q in TEMPLATES.values()}
    exclude.update(("화면 8 1 | 포장 4 | 대진 2","포장 3 | 포장 2","근무 3 4 | 대기 5"))
    avoid={n+d for n in (128,256,512,1000,4096,65536,100003,999983) for d in (-1,0,1)}
    r=rng.randint
    while len(seen)<256:
        ops=[]
        for _ in range(2+len(seen)%5):
            k=r(2,37)
            options=[
                ("포장",r(2,60)), ("대기",r(2,41)),
                ("근무",r(1,20),r(1,10)), ("대진",r(2,9)),
                ("회전",k,r(0,k-1)), ("화면",k,r(0,k-1)),
                ("보충",r(1,17),r(0,16),r(1,32)),
            ]
            ops.append(rng.choice(options))
        spec=" | ".join(" ".join(str(v) for v in item) for item in ops)
        if spec in seen or spec in exclude:
            continue
        seen.add(spec)
        inputs=[]
        while len(inputs)<32:
            n=r(150,65000)
            if n not in avoid and n not in inputs:
                inputs.append(n)
        yield ops,"흐름: 19 | "+spec,inputs


NODE=r"""
const input=JSON.parse(require("fs").readFileSync(0,"utf8"));
const engine=createZero(AX_DATA),lab=counterLab(engine);
let n=0;
for(const r of input.rows){
  const result=engine.answer(r.question);
  if(result.status!=="SOLVED")throw Error("input "+r.index);
  const seq=lab.run(result,[]).sequence;
  require("node:assert/strict").deepStrictEqual(seq,r.hypothesis,"hypothesis "+r.index);
  for(let i=0;i<32;i++){
    const item={...result.plan,x:[r.inputs[i]]}, check=engine.solve(item);
    const suggested=seq.status==="checked"?extrapolate(seq,item.x[0]):null;
    const method=seq.status==="checked"?(suggested===check.value?"periodic":"rejected"):"original";
    if(check.value!==r.values[i]||!engine.verify(item,check)||method!==r.methods[i])throw Error("transfer "+r.index);
    n++;
  }
}
for(const q of input.bad)if(engine.answer(q).status!=="HOLD")throw Error("negative "+q);
console.log(JSON.stringify({verified:n,negative:input.bad.length}));
"""


def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        zero,lab=archive(home,DIST,ZIP)
        from axi.task import canonical,digest
        from axi.zero_process import extrapolate,line_points
        out=[]
        for i,(ops,q,inputs) in enumerate(scenarios()):
            assert not set(inputs)&set(line_points())
            entry=zero.answer(q,vary=[(n,) for n in inputs])
            assert zero.verify_answer(q,entry),i
            hyp=entry["lab"]["sequence"]
            learned=[extrapolate(hyp,n) if hyp["status"]=="checked" else None for n in inputs]
            out.append(dict(index=i,question=q,inputs=inputs,hypothesis=hyp,learned=learned,
                values=[e["value"] for e in entry["variations"]],
                methods=[e["method"] for e in entry["variations"]]))
        for q in BAD:
            assert zero.answer(q)["status"]=="HOLD",q
        with ZipFile(DIST) as z:
            html=z.read("AX-ZERO.html")
        from hashlib import sha256
        assert sha256(html).hexdigest()=="c853b5f26fe7757fd3f10e571fb6e8621789383f56b2e1bdb365de96b27d40ba"
        script=home/"parallel.cjs"
        script.write_text(html.decode().split("<script>")[1].split("</script>")[0]+NODE,encoding="utf8")
        proc=subprocess.run(["node",str(script)],cwd=home,input=canonical(dict(rows=out,bad=BAD)),
                            text=True,encoding="utf8",capture_output=True,timeout=110)
        assert proc.returncode==0,proc.stderr[:800]
        parity=json.loads(proc.stdout)
        assert parity==dict(verified=8192,negative=16)
        signature=digest(out)
        path=Path(os.environ["RUNNER_TEMP"])/"axi-r045.json"
        with path.open("xb") as f:
            f.write(canonical(out).encode())
        print("R001 "+canonical(dict(case="frozen",os=sys.platform,zip=ZIP,sha=signature,tasks=len(out),**parity)))
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
            f.write("fingerprint="+signature+"\n")


if __name__=="__main__":
    main()
