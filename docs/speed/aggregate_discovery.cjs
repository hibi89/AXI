const fs=require("node:fs"), assert=require("node:assert/strict");
const a20=rows=>{
const tasks=["echo","lens","ink","drones","mosaic","music","festival","mirror"],arms=["first","retry","base","auto","strict"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==2560||!one("controls").split_hold||one("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.map(x=>x.role).join()!=="3,0,1,2"||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.state,checks:choice.audit.checks,rejects:grade.rejects,changed:choice.routes.base!==choice.routes.auto,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(1,2):m==="base"?calls.slice(1):m==="retry"?null:calls;
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="auto"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.auto[i]]++}
 }
}
return out
};
const a21=rows=>{
const tasks=["echo","lens","ink","drones","mosaic","music","festival","mirror"],arms=["first","retry","base","auto","strict","edit"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==3072||!one("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.state,checks:choice.audit.checks,rejects:grade.rejects,edit:choice.audit.edit,changed:choice.routes.auto!==choice.routes.edit,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(1,2):m==="base"?calls.slice(1):m==="retry"?null:calls;
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="edit"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.edit[i]]++}
 }
}
return out
};
const a22=rows=>{
const tasks=["echo","lens","ink","drones","mosaic","music","festival","mirror"],arms=["first","retry","base","auto","strict","edit","revised"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==3584||!one("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.state,checks:choice.audit.checks,rejects:grade.post,originalRejects:grade.rejects,edit:choice.audit.revision,changed:choice.routes.edit!==choice.routes.revised,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(1,2):m==="base"?calls.slice(1):m==="retry"?null:calls;
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="revised"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.revised[i]]++}
 }
}
return out
};
const a23=rows=>{
const tasks=["elevator","clamp","shutter","barter","badge","stairs","stream","balance"],arms=["first","retry","base","auto","strict","revised"];
const one=(kind,n)=>{let v=rows.filter(r=>r.case===kind&&(!n||r.name===n));if(v.length!==1)throw Error(kind+" "+n);return v[0]};
const freeze=one("frozen"),done=one("complete");
if(freeze.sha!==done.sha||freeze.tasks!==tasks.length||done.tests!==3072||!one("controls").split_hold||one("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={os:one("env").os,frozen:freeze.sha,byName:{},arms:{},transitions:{}};
for(let n of tasks){
 let choice=one("choice",n),grade=one("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.map(x=>x.role).join()!=="3,0,1,2"||choice.routes.first!==choice.sources[0]||choice.sources.length!==3)throw Error(n);
 let g=out.byName[n]={state:choice.audit.state,checks:choice.audit.checks,rejects:grade.post,originalRejects:grade.rejects,edit:choice.audit.revision,changed:choice.routes.base!==choice.routes.revised,arms:{}};
 for(let m of arms){
 let code=grade.codes[m];
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 let needed=m==="first"?calls.slice(1,2):m==="base"?calls.slice(1):m==="retry"?null:calls;
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:needed?.length??null,ms:needed?add(needed.map(x=>x.ms)):null};
 }
}
for(let m of arms){
 let a=tasks.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 out.arms[m]={contracts:tasks.length,solved,rate:pct(solved,tasks.length),ok,wrong,hold,correctPct:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong),calls:m==="retry"?null:sum("calls"),ms:m==="retry"?null:sum("ms")};
 if(m!=="revised"){
 let d=out.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of tasks){let scores=one("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.revised[i]]++}
 }
}
return out
};
const read=(id,os)=>fs.readFileSync("reports/"+id+"/"+os+".jsonl","utf8").trim().split(/\r?\n/).map(s=>JSON.parse(s));
const runs=[[53125747679,a20],[53126450435,a21],[53126551938,a22],[53126678758,a23]];
for(const os of ["linux","win32"]){
 let prior;
 for(const [id,fn] of runs){
  const rows=read(id,os),out=fn(rows);
  const {id:run,sha,job,...saved}=JSON.parse(fs.readFileSync("reports/"+id+"/"+os+".json","utf8"));
  assert.equal(run,id);
  assert.deepEqual(out,saved);
  assert.equal(os,out.os);
  const choices=rows.filter(x=>x.case==="choice");
  if(prior&&fn!==a23)for(const c of prior){
   const same=choices.find(x=>x.name===c.name);
   assert.deepEqual(same.sources,c.sources);
   assert.equal(same.rule,c.rule);
   for(const [k,v] of Object.entries(c.routes))assert.equal(same.routes[k],v);
  }
  prior=choices;
  console.log(id,os,out.arms);
 }
}
