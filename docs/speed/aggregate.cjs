// Node.js, no dependencies. Pass the path to a saved R004-R007 JSONL.
const aggregate = rows=>{
const extended=rows.some(x=>x.case==="regression");
const cases=["repeat","noise","switch","random","hot","scan","phases",...(extended?["bursts","drift","near"]:[]),"planner"],modes=Object.keys(rows.find(x=>x.case==="repeat").rows);
const trials=modes.includes("safe6")?20:16, regressions=extended?modes.length-1:1;
const trace=rows.find(x=>x.case==="trace").order;
if(!rows.some(x=>x.case==="complete"&&x.requests===((cases.length-1)*112+trace.length)*trials*modes.length&&!x.wrong)||rows.filter(x=>x.case==="mission"&&x.original_unchanged&&x.plan==="DRAFT").length!==2*regressions||rows.filter(x=>x.case==="faults"&&!x.missed).length!==regressions)throw Error("control")
let out={},scores={},mean=a=>a.reduce((x,y)=>x+y,0)/a.length,round=n=>+n.toFixed(3);
for(let kind of cases){
 let part=rows.filter(x=>x.case===kind).sort((a,b)=>a.trial-b.trial);if(part.length!==trials||part.some((r,i)=>r.trial!==i))throw Error(kind)
 let a=out[kind]={};
 for(let mode of ["base",...modes.filter(x=>x!=="base")]){
 let data=part.map(x=>x.rows[mode]),times=data.map(x=>x[0]).sort((a,b)=>a-b),med=(times[trials/2-1]+times[trials/2])/2000,used={};
 for(let row of data)for(let [k,n] of Object.entries(row[3]))used[k]=(used[k]||0)+n
 a[mode]={med,max:times[trials-1]/1000,misses:data.reduce((s,x)=>s+x[1],0),switches:data.reduce((s,x)=>s+x[2],0),used,gain:mode==="base"?0:round(100*(1-med/a.base.med)),wins:part.filter(x=>x.rows[mode][0]<x.rows.base[0]).length};
 }}
 for(let m of modes){
 let gains=cases.map(k=>out[k][m].gain),avg=round(mean(gains)),worst=Math.min(...gains)
 scores[m]={avg,worst,gate:avg>=5&&worst>=-5,misses:cases.reduce((s,k)=>s+out[k][m].misses,0)}
 }
return {trace,scores,out}
};
const rows = require("node:fs").readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).map(line=>JSON.parse(line));
console.log(JSON.stringify(aggregate(rows),null,2));
