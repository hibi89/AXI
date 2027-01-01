// Node.js. Pass one archived R014, R015 or R016 JSONL.
const main=rows=>{
 const arms=["first","generic","previous","repair"],names=["parcel","billing","packing","stock","names","audio","robot","image","clock","typography","tournament","matrix","curriculum"];
 const pick=(c,n,a)=>rows.filter(r=>r.case===c&&(!n||r.name===n)&&(!a||r.arm===a));
 const one=(c,n,a)=>{let v=pick(c,n,a);if(v.length!==1)throw Error(c+" "+n+" "+a);return v[0]};
 if(one("complete").tests!==1040||!one("controls").unsafe_rejected||one("download").sha!=="ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")throw Error("controls")
 let out={byName:{},groups:{}};
 for(let n of names){
 let d=one("diagnosis",n),calls=pick("call",n),g=out.byName[n]={priorFailure:d.previous_failure,checked:d.checked,failure:d.kind,actions:d.actions,arms:{}};
 let sets=new Set();
 for(let m of arms){
 let s=one("registration",n,m),t=one("test",n,m),gen=calls.filter(r=>r.role==="first"||r.role===(m==="first"?m:"generic"));
 sets.add(s.test_set);
 if(gen.filter(r=>r.role==="first").length!==1||gen.length!==1+(m==="first"?0:m==="generic"?Number(d.kind!=="pass"):d.calls))throw Error("calls "+n)
 if(t.ok+t.wrong+t.hold!==20||t.hold!==(s.active?0:20)||s.active!==(s.verified===8&&s.train_ok))throw Error("accounting")
 if(["first","generic"].includes(m)&&gen.at(-1).expression!==s.expression)throw Error("mismatch")
 g.arms[m]={active:s.active,train:s.train_ok,verified:s.verified,ok:t.ok,wrong:t.wrong,hold:t.hold,calls:gen.length,ms:gen.reduce((a,b)=>a+b.ms,0),replay:t.ms}
 }
 if(sets.size!==1)throw Error(n);
 }
 for(let [group,list] of Object.entries({new:names.slice(5),prior:names.slice(0,5),all:names})){
 let x=out.groups[group]={};
 for(let m of arms){
 let all=list.map(n=>out.byName[n].arms[m]),sum=k=>+all.reduce((z,a)=>z+Number(a[k]),0).toFixed(3);
 x[m]={n:list.length,train:sum("train"),solved:sum("active"),perfect:all.filter(x=>x.ok===20).length,ok:sum("ok"),wrong:sum("wrong"),hold:sum("hold"),calls:sum("calls"),ms:sum("ms"),replay:sum("replay")};
 }
 }
 return out
};
const followup=r=>{
 let names=["parcel","billing","packing","stock","names","typography"],out={},end=r.at(-1);
 if(end.case!=="complete"||end.tests!==192||end.model_calls!==0)throw Error("incomplete")
 for(let n of names){
 let a=r.find(x=>x.case==="local"&&x.name===n),b=r.find(x=>x.case==="test"&&x.name===n);
 if(!a||!b||b.ok+b.wrong+b.hold!==32||b.hold!==(a.verified===8?0:32))throw Error(n);
 out[n]={verified:a.verified,action:a.action,checked:a.tested,ok:b.ok,wrong:b.wrong,hold:b.hold,elapsed:b.ms}
 }
 return out
};
const rows=require('node:fs').readFileSync(process.argv[2],'utf8').trim().split(/\r?\n/).map(line=>JSON.parse(line));
console.log(JSON.stringify((rows.at(-1).tests===1040?main:followup)(rows),null,2));
