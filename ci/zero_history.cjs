// Recompute the previously published R009 summaries through the original CLI.
const fs=require("node:fs");
const {execFileSync}=require("node:child_process");
const assert=require("node:assert/strict");
for(const os of ["win32","linux"]){
  const base="reports/53116852241/"+os;
  const {id,job,sha,...saved}=JSON.parse(fs.readFileSync(base+".json","utf8"));
  const raw=execFileSync(process.execPath,["docs/speed/aggregate_zero.cjs",base+".jsonl"],{encoding:"utf8"});
  assert.deepEqual(JSON.parse(raw),saved);
  console.log("R009",os,"reproduced");
}
