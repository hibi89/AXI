"""Build or open the actual archive. Check the isolated CLI, JS and local file UI."""
import argparse
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"packaging"),str(ROOT/"ci")]
import zero_build as build
from axi.zero import EXAMPLES,answer,verify_answer
from zero_domains30 import TEXT,inputs
from zero_language_audit import GOOD,HOLD
from axi.zero_counts import EXAMPLES as COUNT,RULES
from axi.zero_process import RULES as PROCEDURES
from zero_domains42 import ALL as NEW42,rows as rows42
from zero_domains34 import TEMPLATES as TRAIN,rows as material_rows
from zero_domains35 import TEMPLATES as NUMERIC,rows as count_rows

NODE=r"""
const engine=createZero(AX_DATA);
const [cases,challenge]=JSON.parse(require("fs").readFileSync(0,"utf8"));
let solved=0,hold=0,altered=0,fail=[];
for(const [q,value] of cases){
  const r=engine.answer(q);
  if(r.status!== (value===null?"HOLD":"SOLVED") || (value!==null&&r.value!==value)){
    fail.push([q,value,r.status,r.value,r.reason]);continue;
  }
  if(value===null){hold++;continue;}
  solved++;
  const ok=x=>engine.verify(r.plan,x);
  if(!ok(r))throw Error("witness");
  for(const part of r.plan.op?["value","proof"]:["value","left","proof","allocation"]){
    const x=JSON.parse(JSON.stringify(r));
    if(part==="value")x.value++;
    if(part==="left")x.left[0]++;
    if(part==="proof")x.proof[x.plan.op?Object.keys(x.proof)[0]:x.plan.slots?"required":"min"]++;
    if(part==="allocation")x.allocation[0][0]++;
    if(ok(x))throw Error("bad "+part);
    altered++;
  }
}
const testLab=counterLab(engine);
for(const [q,src,expected] of challenge){
  const out=engine.answer(q), lab=testLab.run(out,src);
  const actual=[lab.microcases,lab.tested,lab.shared_cases,lab.unanimous_cases,
    lab.shared&&[lab.shared.x,lab.shared.candidates,lab.shared.actual,lab.shared.predicted],
    lab.replacement,lab.induced,lab.active,lab.sequence??null,lab.boundary_probes??null,lab.predictions.map(x=>[x.status,x.predicted??null,x.errors??null])];
  if(JSON.stringify(actual)!==JSON.stringify(expected))fail.push(["lab",q,actual,expected]);
}
console.log(JSON.stringify({node:process.version,solved,hold,altered,lab:challenge.length,mismatches:fail.length,examples:fail.slice(0,4)}));
"""

QA=r"""
<script>
(function(){
 const doc=document.documentElement;
 const el=id=>document.getElementById(id);
 const check=(ok,why)=>{if(!ok)throw Error(why)};
 const type=(id,s)=>{el(id).value=s;el(id).dispatchEvent(new Event("input",{bubbles:true}))};
 try{
  check(el("amount").textContent==="5","start");
  for(const [i,k] of [5,4,6,5].entries()){
   document.querySelector('[data-n="'+i+'"]').click();
   check(el("amount").textContent===String(k)&&el("rows").childElementCount>=2,"sample"+i);
   check(doc.scrollWidth<=innerWidth,"overflow"+i);
  }
  type("q","재고: 사과 10개, 배 7개.\n세트당 사과 2개, 배 1개");
  check(el("detail").hidden&&el("amount").textContent==="—","stale");
  type("guess","6, 6, 5, 4");
  el("go").click();
  check(el("amount").textContent==="5"&&el("claim").textContent.includes("재고 부족")&&el("claim").textContent.includes("일치")&&el("claim").textContent.includes("더 가능"),"check");
  check(el("split").textContent.includes("사과")&&snapshot.left.join(",")==="0,2","remaining");
  type("guess","-7");
  el("go").click();
  check(el("detail").hidden&&!snapshot,"proposal");
  type("guess","");
  type("q","재고: 사과 9개. 세트당 사과 1개. 하나는 남겨줘.");
  el("go").click();
  check(el("detail").hidden&&el("heading").textContent==="계산 보류"&&!snapshot&&!el("rows").children.length,"hold");
  type("q","재고: 사과 1개. 세트당 사과 2개");
  document.dispatchEvent(new KeyboardEvent("keydown",{key:"Enter",ctrlKey:true}));
  check(el("amount").textContent==="0"&&!el("detail").hidden,"zero");
  el("clear").click();
  check(!el("q").value&&!snapshot&&el("detail").hidden,"clear");
  el("demo").click();
  check(snapshot.lab.shared.x.join(",")==="1,1"&&snapshot.lab.shared.candidates.length===3,"joint");
  check(snapshot.lab.shared.predicted===2&&snapshot.lab.shared.actual===0,"oracle");
  check(el("lab").textContent.includes("공통")||el("lab").textContent.includes("모두 같은 오답"),"feedback");
  check(el("lab").scrollWidth<=el("lab").clientWidth+1,"inner");
  const raw=JSON.stringify(snapshot);
  const orig=recheck(raw);
  el("clear").click();
  putRecord(orig);
  check(snapshot.lab.predictions[0].errors===118,"restore");
  for(const part of ["lab","proof","allocation","plan","left","value","sources"]){
    const d=JSON.parse(raw);
    if(part==="lab")d.lab.shared.actual=2;
    if(part==="allocation")d.allocation[0][0]++;
    if(part==="plan")d.plan.x[0]++;
    if(part==="left")d.left[0]++;
    if(part==="value")d.value++;
    if(part==="proof")d.proof.have++;
    if(part==="sources")d.sources[0]="7";
    let rejected=false;
    try{recheck(JSON.stringify(d))}catch(_){rejected=true;}
    check(rejected,"altered-"+part);
  }
  type("formula","window.open(0)");
  el("go").click();
  check(snapshot.lab.predictions[0].status==="invalid","formula");
  type("formula","1\n2\n3\n4\n5\n6\n7");
  el("go").click();
  check(el("detail").hidden,"too-many");
  el("clear").click();
  el("replay").click();
  check(snapshot.lab.induced.formula&&snapshot.lab.induced.validation>0,"induction");
  check(!el("replayInfo").hidden&&snapshot.value===6&&snapshot.lab.predictions[0].predicted===105,"replay-4b");
  check(snapshot.lab.shared.x.join(",")==="0,0,1"&&snapshot.lab.shared.actual===0,"replay-counterexample");
  el("series").open=true;
  type("changes","6, 10, 7\n9, 6, 3");
  el("compare").click();
  check(snapshot.variations.results.map(r=>r.value).join(",")==="2,3","reuse");
  check(snapshot.variations.results.every(r=>r.method==="reconstructed"),"learned-module");
  const batchRaw=JSON.stringify(snapshot);
  putRecord(recheck(batchRaw));
  check(el("comparison").textContent.includes("3세트")&&el("series").open,"reopen");
  const changed=JSON.parse(batchRaw);
  changed.variations.results[0].value++;
  let rejectedBatch=false;
  try{recheck(JSON.stringify(changed))}catch(_){rejectedBatch=true;}
  check(rejectedBatch,"reject-edited-batch");
  type("changes","1, 0, 3\nbroken");
  el("compare").click();
  check(!snapshot.variations&&el("comparison").textContent.includes("2번째"),"bad-series");
  for(const [op,k] of Object.entries({boxes:5,empty:2,extra:4,posts:9,cycles:4,both:2,either:8,exclusive:11})){
    el("problem").value=op;
    el("problem").dispatchEvent(new Event("change"));
    check(el("usage").hidden&&el("amount").textContent===String(k)&&snapshot.lab.microcases>0,op);
    type("changes",snapshot.plan.x.join(","));
    el("compare").click();
    check(snapshot.variations.results[0].value===k&&snapshot.variations.results[0].method==="induced","transfer-"+op);
    check(recheck(JSON.stringify(snapshot)).value===k,"recheck-"+op);
    check(el("replayInfo").hidden&&doc.scrollWidth<=innerWidth,"layout-"+op);
  }
  for(const [op,k] of Object.entries({wait:6,pages:5,growth:121,shift:16,dial:3,play:5,tank:3,stairs:9,flow:3})){
    el("problem").value=op;
    el("problem").dispatchEvent(new Event("change"));
    check(el("usage").hidden&&snapshot.value===k&&snapshot.lab.microcases>0,"process-"+op);
    type("changes",snapshot.plan.x.join(","));
    el("compare").click();
    check(snapshot.variations.results[0].value===k&&recheck(JSON.stringify(snapshot)).value===k,"reproduce-"+op);
    check(doc.scrollWidth<=innerWidth,"layout-"+op);
  }
  type("q","흐름: 289 | 포장 3 | 포장 2");
  type("formula","a//6\na//3//2");
  el("go").click();
  check(snapshot.lab.shared.actual===1&&snapshot.lab.sequence.period===6,"shared-process");
  type("changes","0\n6\n7\n49\n611");
  el("compare").click();
  check(snapshot.variations.results.every(r=>r.method==="periodic"),"learn-process");
  putRecord(recheck(JSON.stringify(snapshot)));
  check(snapshot.variations.results.map(r=>r.value).join(",")==="0,1,2,9,102","repeat-process");
  type("q","흐름: 5 | 포장 1000000");
  el("go").click();
  type("changes","1000001");
  el("compare").click();
  const late=snapshot.variations.results[0];
  check(late.value===2&&snapshot.lab.sequence.status==="rejected","refute-process");
  type("q","흐름: 19 | 포장 13 | 대기 38 | 포장 52 | 화면 24 0");
  type("formula","min(1,a)\na-max(0,a-1)");
  el("go").click();
  check(snapshot.lab.boundary_probes>0&&snapshot.lab.shared.x[0]===482&&snapshot.lab.shared.actual===0,"hidden-zero");
  check(snapshot.lab.sequence.status==="rejected"&&snapshot.lab.sequence.at===482,"retract-period");
  type("q","흐름: 5 | 대기 82");
  el("go").click();
  const witness=snapshot.lab.sequence;
  check(witness.at===83&&witness.predicted===-1&&witness.actual===81&&snapshot.value===77,"negative-proof");
  const old=makeRecord(snapshot.input,snapshot.claims,snapshot.sources,true,true);
  old.version="AX ZERO 1.1";
  old.lab.sequence.predicted=null;
  check(recheck(JSON.stringify(old)).lab.sequence.predicted===-1,"recover-1.1");
  old.lab.sequence.actual=82;
  let refused=false;
  try{recheck(JSON.stringify(old))}catch(_){refused=true}
  check(refused,"bad-1.1");
  const older=makeRecord(AX_DATA.replay.question,[],AX_DATA.replay.sources,true);
  older.version="AX ZERO 1.0";
  check(recheck(JSON.stringify(older)).value===6,"recover-1.0");
  document.querySelector('[data-n="1"]').click();
  check(!el("usage").hidden,"redisplay");
  el("clear").click();
  el("guide").open=true;
  check(doc.scrollWidth<=innerWidth,"guide");
  doc.dataset.qa="pass";
 }catch(e){doc.dataset.qa="error-"+e.message;}
 doc.dataset.width=String(innerWidth);
})();
</script>
"""


def sha(body):
    return hashlib.sha256(body).hexdigest()


def cli(folder):
    archive=folder/"AX-ZERO.pyz"
    prefix=[sys.executable,"-I","-B","-X","utf8"]
    def call(*args,rc=0):
        result=subprocess.run([*prefix,str(archive),*args,"--json"],cwd=folder,
                              capture_output=True,timeout=20,encoding="utf8")
        assert result.returncode==rc,(result.returncode,result.stderr[:1200])
        return json.loads(result.stdout)
    out=call("--demo","--lab","--formula","sum([min(a,b),(a+b)//2])","--proposal","6","--proposal","6")
    assert out["value"]==5 and out["audit"]["shared_error"] and out["lab"]["microcases"]==121
    assert out["lab"]["predictions"][0]["errors"]==118
    assert verify_answer(EXAMPLES[0],out)
    assert call("재고: 사과 10개, 배 4개. 세트당 사과 1개, 배 1개")["value"]==4
    assert call("--demo","--vary","1,1","--vary","12,12")["variations"][1]["value"]==8
    assert call("--demo","--vary","3,4,5",rc=3)["status"]=="HOLD"
    assert call(COUNT[5],"--formula","c // lcm(a,b) + 1")["lab"]["predictions"][0]["status"]=="refuted"
    assert call("재고: 사과 1개. 세트당 배 3개",rc=3)["status"]=="HOLD"
    src=("import sys;sys.path.insert(0,sys.argv[1]);import axi.zero_desktop,axi.model;"
         "assert sys.argv[1] in axi.zero_desktop.__file__")
    subprocess.run([*prefix,"-c",src,str(archive)],cwd=folder,timeout=20,check=True)


def node_checks(html,folder):
    rng=random.Random(21312)
    samples=list(EXAMPLES)+["",None,"\x00","재고: 핀 1개. 세트당 핀 1개"*160]
    for path in sorted((ROOT/"tests").glob("test_zero_lab_*.py")):
        for obj in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
            if isinstance(obj,ast.Constant) and isinstance(obj.value,str) and len(obj.value)>=16:
                samples.append(obj.value)
    samples.extend([q for q,_ in GOOD]+HOLD+list(COUNT))
    extra=[r["example"] for r in PROCEDURES.values()]+["흐름: 19 | 포장 13 | 대기 38 | 포장 52 | 화면 24 0","흐름: 5 | 대기 82","흐름: 2 | 포장 75","흐름: 5 | 포장 1000000",
        "흐름: 8 | 포장 3 | 포장 2","흐름: 729 | 근무 3 4 | 대기 5"]
    samples.extend(extra)
    for tasks,rows in [(NUMERIC,count_rows),(TRAIN,material_rows),(NEW42,rows42)]:
        for name,line in tasks.items():
            samples.extend(line.format(*row) for row in rows(name))
    for name,template in TEXT.items():
        samples.extend(template.format(**x) for x in inputs(name,"qa-031",64,True))
    for t in range(320):
        n=1+t%8
        names=list("가나다라마바사아"[:n])
        amounts=[rng.choice((0,1,10,10**12,rng.randrange(10**10))) for _ in names]
        stock=", ".join(f"{a} {b}개" for a,b in zip(names,amounts))
        def slot(mask):
            label="/".join(v for i,v in enumerate(names) if mask & (1<<i))
            return label+" "+str(rng.choice((1,5,1000000,rng.randint(1,60))))+"개"
        def recipe():
            return " + ".join(slot(1<<i) for i in rng.sample(range(n),rng.randint(1,n)))
        masks=rng.sample(range(1,1<<n),rng.randint(1,min(12,(1<<n)-1)))
        term=" + ".join(map(slot,masks)) if t//8%2 else recipe()+" | "+recipe()
        q="재고: "+stock+". 세트당 "+term
        assert answer(q)["status"]=="SOLVED",(q,answer(q))
        samples.append(q)
    cases=[[q,answer(q).get("value")] for q in dict.fromkeys(samples)]
    replay=json.loads((ROOT/"packaging"/"zero"/"replay.json").read_bytes())
    evidence=ROOT/"reports"/str(replay["run"])/"win32.jsonl"
    row=next(r for r in map(json.loads,evidence.read_bytes().splitlines())
             if r.get("name")==replay["name"] and r["case"]=="choice")
    assert row["lab"]["model_candidates"]==replay["sources"] and row["question"]==replay["question"]
    challenge=[]
    probes=[
        ["sum([min(a,b),(a+b)//2])","a+b","2*min(a,b)","min(a,b,(a+b)//3)"],
        ["a//0","abs(a-b)","a//-3","b%(-2)","min(a)","x"],
        ["2**8","__import__('os')","(b+c)*2%3","min([a,b])","sum([a,-b])","a//3"],
    ]
    for i,q in enumerate(extra+list(EXAMPLES)+[s.format(**inputs(k,"lab-31",1)[0]) for k,s in TEXT.items()]+list(COUNT)+[replay["question"]]+[line.format(*material_rows(k)[0]) for k,line in TRAIN.items()]):
        suite=list(probes)
        if q in extra:
            suite.append(["a + 1","1 + a","a * 2"])
        if q in COUNT:
            suite.append([list(RULES.values())[COUNT.index(q)]["formula"],"a+b","b+a"])
        if q==replay["question"]:
            suite.append(replay["sources"])
        for src in suite:
            lab=answer(q,formulas=src)["lab"]
            joint=lab["shared"]
            expected=[lab["microcases"],lab["tested"],lab["shared_cases"],lab["unanimous_cases"],
                joint and [list(joint["stock"].values()),joint["candidates"],joint["actual"],joint["predicted"]],
                lab["replacement"],lab["induced"],lab["active"],lab.get("sequence"),lab.get("boundary_probes"),[[r["status"],r.get("predicted"),r.get("errors")] for r in lab["predictions"]]]
            challenge.append([q,src,expected])
    script=folder/"verify.cjs"
    script.write_text(html.split("<script>")[1].split("</script>")[0]+NODE,encoding="utf8")
    result=subprocess.run(["node",str(script)],cwd=folder,input=json.dumps([cases,challenge]),encoding="utf8",
                          capture_output=True,timeout=80)
    assert result.returncode==0,result.stderr[-1600:]
    test=json.loads(result.stdout)
    assert test["mismatches"]==0,test
    return test


def chrome_checks(path,screenshot=False):
    folder=path.parent
    exe=shutil.which("google-chrome") or shutil.which("chromium")
    if not exe and os.name=="nt":
        for base in ("PROGRAMFILES","PROGRAMFILES(X86)","LOCALAPPDATA"):
            for sub in ("Google/Chrome/Application/chrome.exe","Microsoft/Edge/Application/msedge.exe"):
                file=Path(os.environ.get(base,""))/sub
                if file.is_file():
                    exe=str(file)
                    break
            if exe:
                break
    assert exe,"no Chrome or Edge on hosted runner"
    html=path.read_text(encoding="utf8")
    check=folder/"ui.html"
    check.write_text(html.replace("</body>",QA+"</body>"),encoding="utf8")
    widths=[]
    for size in ("390,844","900,950","1376,1080"):
        start=[exe,"--headless","--no-first-run","--disable-gpu","--disable-background-networking",
               "--disable-sync","--no-default-browser-check","--disable-extensions","--window-size="+size,
               "--user-data-dir="+str(folder/("profile"+size[:3]))]
        r=subprocess.run([*start,"--dump-dom",check.as_uri()],capture_output=True,timeout=80)
        dom=r.stdout.decode("utf8","replace")
        assert r.returncode==0 and 'data-qa="pass"' in dom[:500],(dom[:400],r.stderr.decode("utf8","replace")[-700:])
        widths.append(int(re.search('data-width="([0-9]+)"',dom)[1]))
    if screenshot:
        screen=folder/"demo.html"
        screen.write_text(html.replace("</body>",'<script>document.getElementById("replay").click()</script></body>'),encoding="utf8")
        start=[arg if not arg.startswith("--window-size") else "--window-size=1376,1700" for arg in start]
        preview=folder/"screen.png"
        subprocess.run([*start,"--screenshot="+str(preview),screen.as_uri()],
                       capture_output=True,timeout=80,check=True)
        build.emit("PREVIEW",preview.read_bytes())
    rt=subprocess.run(["node",str(ROOT/"ci"/"zero_file_roundtrip.cjs"),exe,str(path)],
                      capture_output=True,timeout=80)
    assert rt.returncode==0,rt.stderr.decode("utf8","replace")[-1300:]
    return dict(exe=Path(exe).name,widths=widths,roundtrip=json.loads(rt.stdout))


def main():
    opts=argparse.ArgumentParser()
    opts.add_argument("--dist",action="store_true")
    opts.add_argument("--emit",action="store_true")
    opts.add_argument("--screenshot",action="store_true")
    args=opts.parse_args()
    body=build.bundle()
    html=build.browser()
    if args.dist:
        folder=ROOT/"zero-dist"
        packed=(folder/"AX-ZERO.zip").read_bytes()
        assert html==(folder/"AX-ZERO.html").read_bytes()
        assert body==packed,(sha(body),sha(packed))
        body=packed
        for line in (folder/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
            expected,name=line.split()
            assert expected==sha((folder/name).read_bytes())
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work=Path(tmp)/"AX 테스트"
        work.mkdir()
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            assert set(z.namelist())=={"AX-ZERO.html","AX-ZERO.cmd","AX-ZERO.pyz","START.md","SHA256SUMS.txt"}
            assert z.testzip() is None
            z.extractall(work)
        for line in (work/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
            expected,name=line.split()
            assert expected==sha((work/name).read_bytes())
        assert b'start "" "%~dp0AX-ZERO.html"' in (work/"AX-ZERO.cmd").read_bytes()
        assert (work/"AX-ZERO.html").read_bytes()==html
        cli(work)
        node=node_checks(html.decode(),work)
        ui=chrome_checks(work/"AX-ZERO.html",args.screenshot)
    print("R001 "+json.dumps(dict(case="package",os=sys.platform,dist=args.dist,
          zip=sha(body),html=sha(html),size=len(body),node=node,ui=ui)))
    if args.emit:
        build.emit("ZIP",body)
        build.emit("HTML",html)


if __name__=="__main__":
    main()
