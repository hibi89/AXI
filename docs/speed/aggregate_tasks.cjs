// Node.js. Pass one saved R010/R011 JSONL path.
const r010=rows=>{
 const names=["parcel","labels","stock","alarm"],arms=["always","zero","review"],last=rows.at(-1);
 const trials=rows.filter(r=>r.case==="trial"),learn=rows.filter(r=>r.case==="learn"),controls=rows.filter(r=>r.case==="control");
 if(last.case!=="complete"||trials.length!==72||learn.length!==8||last.reviewed!==4||controls.length!==4+3*(4+last.learned))throw Error("incomplete");
 const sum=a=>+a.reduce((x,y)=>x+y,0).toFixed(3),round=x=>+x.toFixed(4);
 const stat=rs=>({n:rs.length,ok:rs.filter(x=>x.status==="correct").length,wrong:rs.filter(x=>x.status==="wrong").length,reject:rs.filter(x=>x.status==="rejected").length,calls:sum(rs.map(x=>x.usage.length)),reuse:rs.filter(x=>x.route==="L2").length,badReuse:rs.filter(x=>x.route==="L2"&&x.status!=="correct").length,ms:sum(rs.map(x=>x.total))});
 const pair=(rs,arm,setup)=>{
 let a=rs.filter(x=>x.arm==="always"),z=rs.filter(x=>x.arm===arm),ok=[];
 for(let b of a){
 let p=z.find(x=>x.name===b.name&&x.i===b.i);
 if(!p)throw Error("pair");
 if(b.status==="correct"&&p.status==="correct"){
 if(b.output!==p.output)throw Error("different correctness");
 ok.push([b.total,p.total]);
 }}
 let base=sum(ok.map(x=>x[0])),auto=sum(ok.map(x=>x[1]));
 return {n:ok.length,base,auto,ratio:auto?round(base/auto):null,gain:base?round(100*(1-auto/base)):null,wins:ok.filter(x=>x[0]>x[1]).length,setup,allWithSetup:sum([setup,stat(z).ms])}
 };
 let res={names:{},overall:{},vs:{}};
 for(let name of names){
 let block=trials.filter(x=>x.name===name),seed=learn.find(x=>x.name===name&&!x.manual);
 if(!controls.some(x=>x.name===name&&x.variant==="cold")||!seed||seed.seed.usage.length!==1)throw Error("seed")
 let group=res.names[name]={learned:seed.passed,verified:seed.verified,seed:seed.seed.status,arms:{}};
 for(let a of arms){
 let ss=block.filter(x=>x.arm===a);
 if(ss.length!==6||new Set(ss.map(x=>x.i)).size!==6)throw Error("count");
 for(let x of ss){
 let hit=a==="review"||(a==="zero"&&seed.passed);
 if(x.route!==(hit?"L2":"L3")||x.usage.length!==Number(!hit))throw Error("route");
 if(!hit&&x.usage[0].prompt!==seed.seed.usage[0].prompt)throw Error("prompt");
 if(a==="zero"&&hit&&x.expression!==seed.seed.expression)throw Error("expression");
 }
 group.arms[a]=stat(ss)
 }
 group.paired=pair(block,"zero",seed.ms)
 }
 for(let a of arms)res.overall[a]=stat(trials.filter(x=>x.arm===a))
 for(let a of ["zero","review"])res.vs[a]=pair(trials,a,sum(learn.filter(x=>x.manual===(a==="review")).map(x=>x.ms)));
 res.pass=res.vs.zero.n>=12&&res.vs.zero.gain>=20&&res.overall.zero.ok>=res.overall.always.ok&&!res.overall.zero.badReuse;
 return res
};
const r011=rows=>{
 const names=["parcel","labels","stock","alarm"],arms=["always","zero","review"],last=rows.at(-1);
 const retry=rows.filter(x=>x.case==="retry");
 const trials=rows.filter(r=>r.case==="trial"),learn=rows.filter(r=>r.case==="learn"),controls=rows.filter(r=>r.case==="control");
 if(last.case!=="complete"||trials.length!==72||learn.length!==8||last.reviewed!==4||controls.length!==4+3*(4+last.learned))throw Error("incomplete");
 const sum=a=>+a.reduce((x,y)=>x+y,0).toFixed(3),round=x=>+x.toFixed(4);
 const stat=rs=>({n:rs.length,ok:rs.filter(x=>x.status==="correct").length,wrong:rs.filter(x=>x.status==="wrong").length,reject:rs.filter(x=>x.status==="rejected").length,calls:sum(rs.map(x=>x.usage.length)),reuse:rs.filter(x=>x.route==="L2").length,badReuse:rs.filter(x=>x.route==="L2"&&x.status!=="correct").length,ms:sum(rs.map(x=>x.total))});
 const pair=(rs,arm,setup)=>{
 let a=rs.filter(x=>x.arm==="always"),z=rs.filter(x=>x.arm===arm),ok=[];
 for(let b of a){
 let p=z.find(x=>x.name===b.name&&x.i===b.i);
 if(!p)throw Error("pair");
 if(b.status==="correct"&&p.status==="correct"){
 if(b.output!==p.output)throw Error("different correctness");
 ok.push([b.total,p.total]);
 }}
 let base=sum(ok.map(x=>x[0])),auto=sum(ok.map(x=>x[1]));
 return {n:ok.length,base,auto,ratio:auto?round(base/auto):null,gain:base?round(100*(1-auto/base)):null,wins:ok.filter(x=>x[0]>x[1]).length,setup,allWithSetup:sum([setup,stat(z).ms])}
 };
 let res={names:{},overall:{},vs:{}};
 for(let name of names){
 let block=trials.filter(x=>x.name===name),initial=learn.find(x=>x.name===name&&!x.manual),seed=retry.find(x=>x.name===name)||initial;
 if(!controls.some(x=>x.name===name&&x.variant==="cold")||!seed||seed.seed.usage.length!==1)throw Error("seed")
 if((seed!==initial)===initial.passed)throw Error("retry"); let group=res.names[name]={retry:seed!==initial,first:initial.seed.status,learned:seed.passed,verified:seed.verified,seed:seed.seed.status,arms:{}};
 for(let a of arms){
 let ss=block.filter(x=>x.arm===a);
 if(ss.length!==6||new Set(ss.map(x=>x.i)).size!==6)throw Error("count");
 for(let x of ss){
 let hit=a==="review"||(a==="zero"&&seed.passed);
 if(x.route!==(hit?"L2":"L3")||x.usage.length!==Number(!hit))throw Error("route");
 if(!hit&&x.usage[0].prompt!==initial.seed.usage[0].prompt)throw Error("prompt");
 if(a==="zero"&&hit&&x.expression!==seed.seed.expression)throw Error("expression");
 }
 group.arms[a]=stat(ss)
 }
 group.paired=pair(block,"zero",seed.ms+(seed===initial?0:initial.ms))
 }
 for(let a of arms)res.overall[a]=stat(trials.filter(x=>x.arm===a))
 for(let a of ["zero","review"])res.vs[a]=pair(trials,a,sum([...learn,...retry].filter(x=>x.manual===(a==="review")).map(x=>x.ms)));
 res.pass=res.vs.zero.n>=12&&res.vs.zero.gain>=20&&res.overall.zero.ok>=res.overall.always.ok&&!res.overall.zero.badReuse;
 return res
};
const rows=require("node:fs").readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).map(line=>JSON.parse(line));
const aggregate=rows.some(row=>row.case==="retry") || process.argv[2].includes("53119097505") || process.argv[3]==="R011" ? r011 : r010;
console.log(JSON.stringify(aggregate(rows),null,2));
