// From repository root, without a network connection or a model. The grader's individual
// outcome codes are authoritative here; CI independently validates raw outputs against oracles.
const fs=require("node:fs");
const assert=require("node:assert/strict");
const joint=(rows,version)=>{
 const older=version===32;
 const names=["shelter","mosaic","samples","drives","필름","잔치","인쇄","배지"];
 const fresh=["audio","survey","fixture","studio","학습","모둠","영상","직물"];
 const counts=version===35;
 const groups=counts?{counts:["boxes","empty","extra","posts","cycles","both","either","exclusive"]}:older?{original:names}:{repeat:names,new:fresh};
 const keys=older?["first","vote","contract","repair","text"]:["first","vote","trigger","repair","text"];
 const check=(v,msg)=>{if(!v)throw Error("invalid "+version+": "+msg)};
 const one=(kind,name)=>{const v=rows.filter(x=>x.case===kind&&(!name||x.name===name));check(v.length===1,kind+(name||""));return v[0]};
 const freeze=one("frozen"),end=one("complete");
 const total=Object.keys(groups).length*8;
 check(one("download").sha==="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328","weights");
 check(freeze.tasks===total&&end.tests===total*64*keys.length&&freeze.sha===end.sha,"freeze");
 const result={os:one("env").os,frozen:freeze.sha,groups:{}};
 const sum=a=>a.reduce((x,y)=>x+y,0),pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
 const count=(s,x)=>s.split(x).length-1;
 for(const [id,part] of Object.entries(groups)){
   const g=result.groups[id]={perTask:{},arms:{},changes:{},calls:0,modelSeconds:0,variableFree:0,invalid:0,confirmed:0,shared:0,unanimous:0,allThreeTasks:0,modelContracts:0};
   const grades=part.map(name=>{
     const c=one("choice",name),r=one("grade",name),b=c.lab;
     check(rows.indexOf(c)<rows.indexOf(freeze)&&rows.indexOf(r)>rows.indexOf(freeze),"grade order");
     check(c.hashes===r.inputs&&(older||c.group===id)&&c.calls.length===(older?4:3),"inputs");
     check(c.calls.every((v,i)=>v.key===(i===3?"contract":"expression")&&v.ms>0&&Number.isFinite(v.ms)),"calls");
     check(b.model_candidates.length===3&&b.predictions.length===3&&b.microcases>0,"candidates");
     check((b.tested===b.microcases+1||counts&&b.tested===b.microcases)&&b.shared_cases>=b.unanimous_cases&&b.shared_cases<=b.tested,"small cases");
     check(b.shared_cases? r.confirmed===true&&b.shared&&b.shared.actual!==b.shared.predicted&&b.shared.candidates.length>=2:r.confirmed===null&&!b.shared,"counterexample");
     const d=g.perTask[name]={confirmed:r.confirmed,micro:b.microcases,tested:b.tested,shared:b.shared_cases,unanimous:b.unanimous_cases,
                variableFree:b.model_candidates.filter(s=>!/\b[a-h]\b/.test(s)).length,
                invalid:b.predictions.filter(p=>p.status==="invalid").length,arms:{}};
     g.calls+=c.calls.length;g.modelSeconds+=sum(c.calls.map(e=>e.ms))/1000;
     g.variableFree+=d.variableFree;g.invalid+=d.invalid;g.confirmed+=Number(!!r.confirmed);
     g.shared+=d.shared;g.unanimous+=d.unanimous;g.allThreeTasks+=Number(d.unanimous>0);
     if(older)g.modelContracts+=Number(c.match);
     if(counts){
       check(c.direct_call.key==="value"&&c.direct_call.ms>0,"direct call");
       check(r.direct===(c.direct===null?"H":c.direct===c.example_value?"C":"W"),"direct numeric check");
       if(!g.direct)g.direct={C:0,W:0,H:0};
       g.direct[r.direct]++;
       g.calls++;
       d.direct=r.direct;
       g.modelSeconds+=c.direct_call.ms/1000;
     }
     for(const m of keys){
       const s=r.codes[m],v=c.values[m];
       check(/^[CWH]{64}$/.test(s)&&v.length===64&&v.every((x,i)=>(s[i]==="H")===(x===null)),"codes "+m);
       d.arms[m]=[count(s,"C"),count(s,"W"),count(s,"H")];
     }
     if(!older)check(r.codes.trigger===(b.shared?r.codes.repair:r.codes.vote),"trigger");
     return r;
   });
   g.modelSeconds=+g.modelSeconds.toFixed(3);
   if(!older)delete g.modelContracts;
   for(const m of keys){
     const codes=grades.map(r=>r.codes[m]),all=codes.join(""),ok=count(all,"C"),wrong=count(all,"W"),hold=count(all,"H");
     const solved=codes.filter(s=>s==="C".repeat(64)).length;
     g.arms[m]={solved,solvePct:pct(solved,8),ok,wrong,hold,accuracy:pct(ok,512),errorPct:pct(wrong,512),holdPct:pct(hold,512),answeredAccuracy:pct(ok,ok+wrong)};
   }
   for(const target of older?["repair"]:["trigger","repair"]){
     const d=g.changes[target]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
     for(const {codes} of grades)for(let k=0;k<64;k++)d[codes.vote[k]+codes[target][k]]++;
     const a=g.arms[target],v=g.arms.vote;
     a.pass=a.solved>v.solved&&a.ok>v.ok&&a.wrong===0&&g.confirmed>0;
   }
 }
 return result;
};
const transfer=(rows,version)=>{
 const old=version===37;
 const check=(ok,msg)=>{if(!ok)throw Error("R0"+version+" "+msg)};
 const only=(kind,n,g)=>{const a=rows.filter(r=>r.case===kind&&(!n||r.name===n)&&(!g||r.group===g));check(a.length===1,kind);return a[0]};
 const freeze=only("frozen"),done=only("complete");
 check(freeze.tasks===(old?24:16)&&freeze.sha===done.sha&&done.tests===64*3*(old?24:32),"count");
 const cases=rows.filter(x=>x.case==="learn");
 check(cases.length===freeze.tasks&&new Set(cases.map(r=>r.name)).size===cases.length,"duplicates");
 const modes=old?["induced","guard","certified"]:["induced","active","checked"];
 const groups=old?["material","counts","all"]:["old","fresh"];
 const pct=(x,n)=>n?+(100*x/n).toFixed(3):null;
 const r={os:freeze.os,frozen:freeze.sha,groups:{},per:{}};
 const count=(s,c)=>s.split(c).length-1;
 for(const rec of cases){
   check(rows.indexOf(rec)<rows.indexOf(freeze),"order");
   const v=r.per[rec.name]={ms:rec.ms};
   if(old)v.formula=rec.learned.formula;
   else {
     v.queries=rec.program?.queries??null;
     v.minima=rec.program?.minima??null;
     v.route=rec.program?.kind??null;
     check(rec.values.old.inputs!==rec.values.fresh.inputs,"dup inputs");
   }
 }
 for(const group of groups){
   const grades=rows.filter(x=>x.case==="grade"&&(group==="all"||x.group===group));
   check(grades.length===(group==="counts"?8:group==="all"?24:16),"size");
   const s=r.groups[group]={arms:{},changes:{}};
   for(const entry of grades){
     const e=only("learn",entry.name),input=old?e.inputs:e.values[group].inputs,outputs=old?e.values:e.values[group].outputs;
     check(rows.indexOf(freeze)<rows.indexOf(entry)&&entry.inputs===input,"order or input");
     const per=r.per[entry.name][group]={};
     for(const key of modes){
       const c=entry.codes[key];
       check(/^[CWH]{64}$/.test(c)&&outputs[key].length===64&&outputs[key].every((x,i)=>(x===null)===(c[i]==="H")),"truncated");
       per[key]=[count(c,"C"),count(c,"W"),count(c,"H")];
     }
   }
   for(const key of modes){
     const codes=grades.map(x=>x.codes[key]),all=codes.join(""),total=all.length,contracts=codes.length,solved=codes.filter(c=>c==="C".repeat(64)).length;
     const ok=count(all,"C"),wrong=count(all,"W"),hold=count(all,"H");
     s.arms[key]={contracts,total,solved,solvePct:pct(solved,contracts),ok,wrong,hold,accuracy:pct(ok,total),errorPct:pct(wrong,total),holdPct:pct(hold,total),answeredAccuracy:pct(ok,ok+wrong)};
     if(key!=="induced"){
       const d=s.changes[key]={CC:0,CW:0,CH:0,WC:0,WW:0,WH:0,HC:0,HW:0,HH:0};
       for(const {codes} of grades)for(let i=0;i<64;i++)d[codes.induced[i]+codes[key][i]]++;
     }
   }
 }
 return r;
};
const records=[[32,53134638427,"f2f3782a07498c4155ae811fec8be5a1e2d7168c"],[34,53135243168,"2e66b4f26ad71b3f92663b73859ef312fe357c16"],[35,53136089418,"834a8366f686fc79c58b07541a0324206c5e2b76"],[37,53136803732,"f90a1a63e3bdb9be145ef4867837fd498e4dec08"],[38,53137150423,"18f75aee0b02c19059d9ce932c3e607097069758"]];
const seen={};
for(const [version,id,head] of records){
 for(const os of ["win32","linux"]){
   const prefix="reports/"+id+"/"+os;
   const lines=fs.readFileSync(prefix+".jsonl","utf8").trim().split(/\r?\n/).map(x=>JSON.parse(x));
   const {run,job,head:sha1,sha:sha2,...summary}=JSON.parse(fs.readFileSync(prefix+".json","utf8"));
   assert.equal(run,id);
   assert.equal(sha1||sha2,head);
   assert.ok(job);
   const result=(version>=37?transfer:joint)(lines,version);
   assert.deepEqual(result,summary);
   assert.equal(result.os,os);
   if(version===37)seen[os]=lines.filter(row=>row.case==="grade"&&row.group==="material");
   if(version===38){
     for(const g of lines.filter(row=>row.case==="grade"&&row.group==="old")){
       const before=seen[os].find(x=>x.name===g.name);
       assert.equal(before.inputs,g.inputs);
       assert.equal(before.answers,g.answers);
       assert.equal(before.codes.induced,g.codes.induced);
     }
   }
   console.log("R0"+version,os,"verified",Object.keys(result.groups));
 }
}
