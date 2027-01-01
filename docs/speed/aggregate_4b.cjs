// Run with a saved R008 JSONL file as the first argument.
const aggregate = rows=>{
const out={},arms=["plain","base","guard"];
const round=x=>+x.toFixed(4),med=a=>{let t=a.slice().sort((x,y)=>x-y);return t.length?round((t[Math.floor(t.length/2)]+t[Math.floor((t.length-1)/2)])/2):null};
if(rows.at(-1).case!=="complete")throw Error("not finished");
for(let k of ["rules","model"]){
 const rs=rows.filter(x=>x.case===k),n=k==="model"?12:24;
 if(rs.length!==3*n)throw Error("missing runs");
 let good=[],mismatch=[],tokens=0,raw=0;
 for(let i=0;i<n;i++){
  let arr=rs.filter(x=>x.i===i),a=Object.fromEntries(arr.map(x=>[x.arm,x]));
  if(arms.some(m=>!a[m]))throw Error("arm");
  if(k==="model"){
   if(new Set(arr.map(x=>x.usage.prompt)).size!==1)throw Error("input");
   if(new Set(arr.map(x=>x.usage.tokens)).size!==1)tokens++;
   if(new Set(arr.map(x=>x.usage.answer)).size!==1)raw++;
  }
  if(arr.every(x=>x.ok&&x.output===a.plain.output&&x.state===a.plain.state))good.push(a);else mismatch.push(i)
 }
 let result=out[k]={n,paired:good.length,mismatch,tokens,raw,arms:{},versus:{}};
 for(let m of arms){
 let list=good.map(a=>a[m]),u=list.map(x=>x.usage);
 let v=result.arms[m]={correct:rs.filter(x=>x.arm===m&&x.ok).length,ms:med(list.map(x=>x.total)),check:med(list.map(x=>x.check)),misses:list.reduce((s,x)=>s+x.misses,0),holds:list.filter(x=>x.state==="HOLD").length}
 if(k==="model")Object.assign(v,{http:med(u.map(x=>x.ms)),prefill:med(u.map(x=>x.prefill)),decode:med(u.map(x=>x.decode)),tokens:med(u.map(x=>x.tokens)),tps:med(u.map(x=>1000*x.tokens/x.decode)),share:med(list.map(x=>100*x.usage.ms/x.total)),other:med(list.map(x=>x.total-x.usage.ms))})
 }
 for(let m of ["base","plain"]){
 let calc=f=>{let d=good.map(a=>100*(1-f(a.guard)/f(a[m])));return {gain:d.every(Number.isFinite)?med(d):null,wins:good.filter(a=>f(a.guard)<f(a[m])).length,delta:med(good.map(a=>f(a[m])-f(a.guard)))}}
 let v=result.versus[m]={total:calc(x=>x.total)}
 if(m==="base")v.check=calc(x=>x.check);
 if(k==="model"){v.http=calc(x=>x.usage.ms);v.decode=calc(x=>x.usage.decode);v.tpsGain=med(good.map(a=>100*((a.guard.usage.tokens/a.guard.usage.decode)/(a[m].usage.tokens/a[m].usage.decode)-1)));v.other=calc(x=>x.total-x.usage.ms);v.gate=good.length===12&&v.total.gain>=5&&v.total.wins>=10}
 }
}
return out};
const rows = require("node:fs").readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).map(line=>JSON.parse(line));
console.log(JSON.stringify(aggregate(rows),null,2));
