// Node.js, no dependencies. Read a saved R009 JSONL file.
const aggregate = rows=>{
 const arms=["always","zero","rules"],phases=["none","half","both"];
 const round=x=>+x.toFixed(4),sum=a=>round(a.reduce((x,y)=>x+y,0)),median=a=>{let b=a.slice().sort((x,y)=>x-y);return round((b[Math.floor(b.length/2)]+b[Math.floor((b.length-1)/2)])/2)};
 const trials=rows.filter(x=>x.case==="trial"),last=rows.at(-1),seeds=rows.filter(r=>r.case==="seed");
 if(trials.length!==108||last.case!=="complete"||last.offline!==4||!last.revoked_before_output||seeds.length!==2||seeds.some(s=>s.checks.length!==5||!s.checks.every(Boolean)))throw Error("controls");
 let stats={seedMs:sum(seeds.map(s=>s.ms)),calls:sum(trials.map(r=>r.calls)),phases:{}};
 for(let phase of phases){
 let rs=trials.filter(r=>r.phase===phase),ids=[...new Set(rs.map(x=>x.i))],good=[],orders={},different=0;
 if(rs.length!==36||ids.length!==12)throw Error("missing");
 for(let i of ids){
 let g=rs.filter(r=>r.i===i),pair=Object.fromEntries(g.map(x=>[x.arm,x])),order=g.map(x=>x.arm).join("/");
 orders[order]=(orders[order]||0)+1;
 if(arms.some(m=>!pair[m])||g.some(x=>x.total<=0||x.calls!==x.usage.length))throw Error("trial");
 if(pair.zero.calls){
 if(pair.always.usage[0].prompt!==pair.zero.usage[0].prompt)throw Error("prompt");
 if(pair.always.usage[0].answer!==pair.zero.usage[0].answer)different++;
 }
 if(g.every(x=>x.ok&&x.output===pair.rules.output&&x.state===pair.rules.state))good.push(pair);
 }
 if(Object.keys(orders).length!==6||Object.values(orders).some(n=>n!==2)||!good.length)throw Error("order");
 let p=stats.phases[phase]={paired:good.length,answersDifferent:different,arms:{},vs:{}};
 for(let m of arms){
 let a=rs.filter(x=>x.arm===m),times=good.map(x=>x[m].total);
 p.arms[m]={ok:a.filter(x=>x.ok).length,refused:a.filter(x=>!x.ok).map(x=>x.i),businessHold:a.filter(x=>x.ok&&x.state==="HOLD").length,calls:sum(a.map(x=>x.calls)),reuse:a.filter(x=>x.route==="L2").length,pairedSum:sum(times),pairedMedian:median(times),allSum:sum(a.map(x=>x.total))}
 }
 for(let m of ["always","rules"]){
 let total=p.arms[m].pairedSum,z=p.arms.zero.pairedSum;
 p.vs[m]={ratio:round(total/z),gain:round(100*(1-z/total)),pairedMedianGain:median(good.map(x=>100*(1-x.zero.total/x[m].total))),wins:good.filter(x=>x.zero.total<x[m].total).length}
 }
 p.pass=phase==="none"?null:p.paired>=8&&p.arms.zero.ok>=p.arms.always.ok&&p.vs.always.gain>=20
 }
 return stats
};
const rows = require("node:fs").readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).map(line=>JSON.parse(line));
console.log(JSON.stringify(aggregate(rows),null,2));
