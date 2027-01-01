// From the repository root. Reject truncated/missing rows and recompute both summaries.
const fs=require("node:fs");
const assert=require("node:assert/strict");
const aggregate=rows=>{
const tasks=["axles","crates","glue","lights","bouquet","lunch","paper","tools"],arms=["first","retry","base","auto","strict","revised","review","counter","text"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==4608||!one("controls").split_hold||one("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.map(x=>x.role).join()!=="4,5,3,0,1,2"||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let direct=one("text",n);
 if(rows.indexOf(direct)>=rows.indexOf(freeze)||direct.inputs!==grade.inputs||![direct.times,direct.values,direct.verdicts].every(a=>a.length===64)||!direct.times.every(t=>Number.isFinite(t)&&t>=0)||!direct.values.every((v,i)=>v===null?grade.codes.text[i]==="H":Number.isSafeInteger(v)&&direct.verdicts[i]==="solved"&&grade.codes.text[i]!=="H"))throw Error("direct "+n);
 let g=out.byName[n]={state:choice.audit.counter.action,witnesses:choice.audit.counter.witnesses.length,matched:choice.audit.counter.matched,trueErrors:grade.true_errors,changed:choice.routes.review!==choice.routes.counter,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(m!=="text"&&!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="text"?[]:m==="first"?calls.slice(3,4):m==="base"?calls.slice(3):m==="retry"?null:m==="counter"?calls:calls.slice(2);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="text"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.text[i]]++}
 }
}
let times=tasks.flatMap(n=>one("text",n).times).sort((a,b)=>a-b);
out.directMs={sum:add(times),min:times[0],p50:times[255],p95:times[486],max:times[511]};
return out
};
for(const os of ["linux","win32"]){
 const prefix="reports/53132620877/"+os;
 const data=fs.readFileSync(prefix+".jsonl","utf8").trim().split(/\r?\n/).map(s=>JSON.parse(s));
 const {id,sha,job,...reference}=JSON.parse(fs.readFileSync(prefix+".json","utf8"));
 const actual=aggregate(data);
 assert.equal(id,53132620877);
 assert.equal(sha,"f58643eec95a300198de759c2dacf9324896cd44");
 assert.deepEqual(actual,reference);
 console.log(os,actual.arms.counter,actual.arms.text,actual.directMs);
}
