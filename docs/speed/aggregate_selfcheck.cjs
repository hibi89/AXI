const a17=rows=>{
const tasks=["parcel","billing","packing","stock","names","type","streak","wrap","loss","seats","silent","dedup","overlap","median"],arms=["first","clean","retry","selfcheck"];
const only=(kind,name)=>{let a=rows.filter(r=>r.case===kind&&(!name||r.name===name));if(a.length!==1)throw Error(kind+" "+name);return a[0]};
const freeze=only("frozen"),done=only("complete");
if(freeze.sha!==done.sha||freeze.tasks!==14||done.tests!==3584||!only("controls").split_hold||only("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={frozen:freeze.sha,byName:{},groups:{}};
for(let n of tasks){
 let choice=only("choice",n),grade=only("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==choice.sources.length||calls.some((x,i)=>x.role!==i)||choice.routes.first!==choice.sources[0]||![2,3].includes(calls.length))throw Error(n);
 let g=out.byName[n]={calls:calls.length,agree:choice.info.agree,distinct:choice.info.distinct,witness:choice.info.witness,issues:choice.info.diagnostics.map(d=>d.issue),arms:{}};
 for(let m of arms){
 let code=grade.codes[m],len=m==="selfcheck"?calls.length:m==="retry"&&!choice.routes.clean?2:1;
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:len,ms:add(calls.slice(0,len).map(x=>x.ms))};
 }
}
for(let [k,names] of Object.entries({prior:tasks.slice(0,6),novel:tasks.slice(6),all:tasks})){
 let group=out.groups[k]={arms:{},transitions:{}};
 for(let m of arms){
 let a=names.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 group.arms[m]={contracts:a.length,solved,rate:pct(solved,a.length),ok,wrong,hold,correctPct:pct(ok,64*a.length),errorPct:pct(wrong,64*a.length),holdPct:pct(hold,64*a.length),answeredErrorPct:pct(wrong,ok+wrong),calls:sum("calls"),ms:sum("ms")};
 if(m!=="selfcheck"){
 let d=group.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of names){let scores=only("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.selfcheck[i]]++}
 }
 }
}
return out
};
const a18=rows=>{
const tasks=["parcel","billing","packing","stock","names","type","streak","wrap","loss","seats","silent","dedup","overlap","median"],arms=["first","clean","retry","selfcheck","recheck"];
const only=(kind,name)=>{let a=rows.filter(r=>r.case===kind&&(!name||r.name===name));if(a.length!==1)throw Error(kind+" "+name);return a[0]};
const freeze=only("frozen"),done=only("complete");
if(freeze.sha!==done.sha||freeze.tasks!==14||done.tests!==4480||!only("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={frozen:freeze.sha,byName:{},groups:{}};
for(let n of tasks){
 let choice=only("choice",n),grade=only("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||![2,3].includes(choice.sources.length))throw Error(n);
 let g=out.byName[n]={calls:calls.length,agree:choice.info.agree,distinct:choice.info.distinct,witness:choice.info.witness,issues:choice.info.diagnostics.map(d=>d.issue),arms:{}};
 for(let m of arms){
 let code=grade.codes[m],len=0;
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:len,ms:add(calls.slice(0,len).map(x=>x.ms))};
 }
}
for(let [k,names] of Object.entries({prior:tasks.slice(0,6),novel:tasks.slice(6),all:tasks})){
 let group=out.groups[k]={arms:{},transitions:{}};
 for(let m of arms){
 let a=names.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 group.arms[m]={contracts:a.length,solved,rate:pct(solved,a.length),ok,wrong,hold,correctPct:pct(ok,64*a.length),errorPct:pct(wrong,64*a.length),holdPct:pct(hold,64*a.length),answeredErrorPct:pct(wrong,ok+wrong),calls:sum("calls"),ms:sum("ms")};
 if(m!=="recheck"){
 let d=group.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of names){let scores=only("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.recheck[i]]++}
 }
 }
}
return out
};
const a19=rows=>{
const tasks=["parcel","billing","packing","stock","names","type","streak","wrap","loss","seats","silent","dedup","overlap","median"],arms=["first","clean","retry","selfcheck","recheck","checked"];
const only=(kind,name)=>{let a=rows.filter(r=>r.case===kind&&(!name||r.name===name));if(a.length!==1)throw Error(kind+" "+name);return a[0]};
const freeze=only("frozen"),done=only("complete");
if(freeze.sha!==done.sha||freeze.tasks!==14||done.tests!==5376||!only("controls").split_hold)throw Error("incomplete");
const add=a=>+a.reduce((a,b)=>a+b,0).toFixed(3),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
let out={frozen:freeze.sha,byName:{},groups:{}};
for(let n of tasks){
 let choice=only("choice",n),grade=only("grade",n),calls=rows.filter(x=>x.case==="call"&&x.name===n);
 if(rows.indexOf(grade)<rows.indexOf(freeze)||rows.indexOf(choice)>rows.indexOf(freeze)||calls.length!==0||choice.routes.first!==choice.sources[0]||![2,3].includes(choice.sources.length))throw Error(n);
 let g=out.byName[n]={calls:calls.length,agree:choice.info.agree,distinct:choice.info.distinct,witness:choice.info.witness,issues:choice.info.diagnostics.map(d=>d.issue),arms:{}};
 for(let m of arms){
 let code=grade.codes[m],len=0;
 if(!/^[CWH]{64}$/.test(code)||(!choice.routes[m]&&code!=="H".repeat(64)))throw Error(n+" "+m);
 g.arms[m]={ok:code.split("C").length-1,wrong:code.split("W").length-1,hold:code.split("H").length-1,calls:len,ms:add(calls.slice(0,len).map(x=>x.ms))};
 }
}
for(let [k,names] of Object.entries({prior:tasks.slice(0,6),novel:tasks.slice(6),all:tasks})){
 let group=out.groups[k]={arms:{},transitions:{}};
 for(let m of arms){
 let a=names.map(n=>out.byName[n].arms[m]),sum=key=>add(a.map(v=>v[key])),ok=sum("ok"),wrong=sum("wrong"),hold=sum("hold"),solved=a.filter(v=>v.ok===64).length;
 group.arms[m]={contracts:a.length,solved,rate:pct(solved,a.length),ok,wrong,hold,correctPct:pct(ok,64*a.length),errorPct:pct(wrong,64*a.length),holdPct:pct(hold,64*a.length),answeredErrorPct:pct(wrong,ok+wrong),calls:sum("calls"),ms:sum("ms")};
 if(m!=="checked"){
 let d=group.transitions[m]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
 for(let n of names){let scores=only("grade",n).codes;for(let i=0;i<64;i++)d[scores[m][i]+scores.checked[i]]++}
 }
 }
}
return out
};
const rows=require("node:fs").readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).map(s=>JSON.parse(s));
const aggregate={3584:a17,4480:a18,5376:a19}[rows.find(r=>r.case==="complete").tests];
console.log(JSON.stringify(aggregate(rows),null,2));
