// Recount the frozen panels. The Python replay scripts re-run arithmetic and check each payload fingerprint.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");

const summarize = (rows)=>{
const M=(arr,k)=>{
const codes=arr.map(r=>r.codes[k]),s=codes.join(''),t=s.length;
if(!t||s.match(/[^CWH]/)||codes.some(c=>c.length!==(['paired','direct'].includes(k)?4:64)))throw Error(k);
const pct=x=>+(100*x/t).toFixed(3);
const n=["C","W","H"].map(ch=>s.split(ch).length-1);
return {solved:codes.filter(s=>s==='C'.repeat(64)).length,total:t,correct:n[0],wrong:n[1],hold:n[2],acc:pct(n[0]),err:pct(n[1]),defer:pct(n[2])}
};
const all=rows.filter(r=>r.case==="grade"),choices=rows.filter(r=>r.case==="choice");
const flow=all[0]?.group==="flow",expected=flow?8:16;
if(all.length!==expected||choices.length!==expected||rows.at(-1).case!=='complete')throw Error("incomplete");
const groups={};
for(let group of flow?["flow"]:["kits","outside","all"]){
let subset=all.filter(r=>group==='all'||r.group===group),sel=choices.filter(c=>subset.some(r=>r.name===c.name));
const refs=subset.map(r=>r.confirmed);
const names=['vote','trigger','repair','text','direct','paired'];
if(flow)names.push('sequence');
const arms=Object.fromEntries(names.map(k=>[k,M(subset,k)]));
for(let key of ["direct","paired"])arms[key].solved=null;
let calls=sel.map(r=>r.proposals).flat(),direct=sel.map(r=>r.direct).flat();
groups[group]={tasks:subset.length,arms,confirmed:refs.filter(x=>x===true).length,disproved:refs.filter(x=>x===false).length,unanimous:sel.filter(r=>r.shared?.candidates?.length===3).length,learned:sel.filter(r=>flow?r.sequence.status==="checked":r.active).length,triggerOnly:sel.filter(r=>r.shared).length,model_proposals:calls.length,model_direct:direct.length,model_seconds:+([...calls,...direct].reduce((s,r)=>s+r.us,0)/1e6).toFixed(2)};
}
if(flow&&all.every(r=>r.panel)){
const panels=all.map(r=>r.panel);
groups.panel={trials:panels.length,witness:panels.filter(r=>r.witness).length,
   clean_alarm:panels.filter(r=>r.clean_alarm).length,
   wrong:panels.map(r=>r.before).join("").split("W").length-1,
   after_wrong:all.filter(r=>r.panel.witness).map(r=>r.codes.repair).join("").split("W").length-1};
}
return groups;
};

for (const run of [53139118897,53140906477,53142585441]) {
  for (const os of ["win32","linux"]) {
    const path = "reports/"+run+"/"+os;
    const rows=fs.readFileSync(path+".jsonl","utf8").trim().split(/\r?\n/).map(JSON.parse);
    const saved=JSON.parse(fs.readFileSync(path+".json","utf8"));
    assert.equal(rows.find(r=>r.case==="env").os,os);
    assert.equal(rows.find(r=>r.case==="frozen").sha,rows.at(-1).sha);
    assert.deepStrictEqual(summarize(rows),saved);
    console.log(run,os,"reproduced");
  }
}
