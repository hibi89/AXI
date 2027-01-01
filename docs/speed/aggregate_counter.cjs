const fs=require("node:fs"),assert=require("node:assert/strict");
const a26=rows=>{
const tasks=["thermostat","podium","beacon","relay","paper","tunnel","pixels","museum"],arms=["first","retry","base","auto","strict","revised","review","counter"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==4096||!one("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.counter.action,witnesses:choice.audit.counter.witnesses.length,matched:choice.audit.counter.matched,trueErrors:grade.true_errors,changed:choice.routes.review!==choice.routes.counter,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(3,4):m==="base"?calls.slice(3):m==="retry"?null:m==="counter"?calls:calls.slice(2);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="counter"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.counter[i]]++}
 }
}
return out
};
const a27=rows=>{
const tasks=["dispatch","necklace","battery","hills","sleeves","keys","fence","warehouse"],arms=["first","retry","base","auto","strict","revised","review","counter"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==4096||!one("controls").split_hold||one("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.map(x=>x.role).join()!=="4,5,3,0,1,2"||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.counter.action,witnesses:choice.audit.counter.witnesses.length,matched:choice.audit.counter.matched,trueErrors:grade.true_errors,changed:choice.routes.review!==choice.routes.counter,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(3,4):m==="base"?calls.slice(3):m==="retry"?null:m==="counter"?calls:calls.slice(2);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="counter"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.counter[i]]++}
 }
}
return out
};
const a28=rows=>{
const tasks=["dispatch","necklace","battery","hills","sleeves","keys","fence","warehouse"],arms=["first","retry","base","auto","strict","revised","review","counter","allocation"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==4608||!one("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.allocation?.action??'unchanged',witnesses:choice.audit.counter.witnesses.length,matched:choice.audit.counter.matched,trueErrors:grade.true_errors,changed:choice.routes.counter!==choice.routes.allocation,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(3,4):m==="base"?calls.slice(3):m==="retry"?null:m==="counter"?calls:calls.slice(2);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="allocation"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.allocation[i]]++}
 }
}
return out
};
function read(id,os) {
 return fs.readFileSync("reports/"+id+"/"+os+".jsonl","utf8").trim().split(/\r?\n/).map(s=>JSON.parse(s));
}
for(const [id,fn] of [[53130151308,a26],[53130303002,a27],[53131214203,a28]]){
 const groups=["linux","win32"].map(os=>{
  const rows=read(id,os),out=fn(rows);
  const {id:run,sha,job,...saved}=JSON.parse(fs.readFileSync("reports/"+id+"/"+os+".json","utf8"));
  assert.equal(run,id);
  assert.equal(os,out.os);
  assert.deepEqual(out,saved);
  if(fn!==a27)for(const c of read(fn===a26?53128155063:53130303002,os).filter(x=>x.case==="choice")){
   const same=rows.find(x=>x.case==="choice"&&x.name===c.name);
   assert.equal(same.rule,c.rule);
   assert.deepEqual(same.sources,c.sources);
   for(const [k,v] of Object.entries(c.routes))assert.equal(same.routes[k],v);
  }
  console.log(id,os,out.arms,out.transitions[fn===a28?'counter':'review']);
  return rows.filter(r=>r.case==="grade").map(r=>[r.name,r.inputs]);
 });
 assert.deepEqual(...groups);
}
