/* Integer count certificates. The small-input simulation below uses no formulas. */
"use strict";
function countRules(rules) {
  const process=processRules(rules);
  const events=["either","both","exclusive"];
  const gcd=(a,b)=>{while(b){const r=a%b;a=b;b=r;}return a};
  const lcm=(a,b)=>a/gcd(a,b)*b;
  const whole=(n,min=0,max=1e12)=>Number.isSafeInteger(n)&&min<=n&&n<=max;
  const accepts=(op,x,plan)=>{
    if(rules[op]?.process){
      try{process.solve({...plan,op,x});return true}catch(_){return false}
    }
    return x.every(v=>whole(v))&&x[1]>0&&
    (!(events.includes(op)||op==="posts")||x[0]>0)&&(op!=="cycles"||x[1]>x[2]);
  };
  function read(s){
    const extra=process.read(s);
    if(extra)return extra;
    for (const [op,rule] of Object.entries(rules)){
      if(rule.process)continue;
      for(const pattern of rule.patterns){
        const m=s.match(new RegExp("^(?:"+pattern+")$","u"));
        if(!m)continue;
        const x=m.slice(1).map(Number);
        if(!accepts(op,x))throw Error(op==="cycles"&&x[2]>=x[1]?"count_refund":"count_range");
        return {op,x,names:rule.names,units:x.map(()=>null)};
      }
    }
    return null;
  }
  function check(plan,{value:k,proof:p}){
    const {op,x}=plan;
    if(rules[op]?.process)return process.check(plan,{value:k,proof:p});
    if(!rules[op]||!accepts(op,x)||!whole(k,0,2e12)||!p||typeof p!=="object"||Array.isArray(p))return false;
    if(Object.values(p).some(v=>v!==null&&!whole(v,0,2e12)))return false;
    const [a,b,c]=x;
    const same=d=>Object.keys(p).length===Object.keys(d).length&&Object.keys(d).every(i=>p[i]===d[i]);
    if(events.includes(op)){
      const f=p["첫 신호"],s=p["둘째 신호"],j=p["동시에 울림"];
      const interval=(n,v)=>whole(n)&&BigInt(n)*v<=BigInt(c)&&BigInt(n+1)*v>BigInt(c);
      if(!interval(f,BigInt(a))||!interval(s,BigInt(b))||!interval(j,lcm(BigInt(a),BigInt(b))))return false;
      return Object.keys(p).length===3&&k===({both:j,either:f-j+s,exclusive:f-j+s-j})[op];
    }
    if(op==="cycles"){
      const cost=b-c,left=a-k*cost;
      return whole(left)&&left<b&&(!k||left+cost>=b)&&
        same({"순소모":cost,"마지막 시작 직전":k?left+cost:null,"완료 후 잔량":left});
    }
    const n=p[op==="posts"?"구간 수":"상자 수"];
    if(!whole(n)||!((n-1)*b<a&&a<=n*b))return false;
    if(op==="posts")return k===n+1&&same({"구간 수":n,"구간 길이 상한 합":n*b});
    return k===({boxes:n,empty:(b-a%b)%b,extra:Math.max(0,n-c)})[op]&&
      same({"상자 수":n,"전체 자리":n*b,"남는 자리":n*b-a});
  }
  function solve(plan){
    if(rules[plan.op]?.process)return process.solve(plan);
    const {op,x}=plan,[a,b,c]=x;
    let value,proof;
    if(events.includes(op)){
      const first=Math.floor(c/a),second=Math.floor(c/b),both=Number(BigInt(c)/lcm(BigInt(a),BigInt(b)));
      value=({both,either:first+second-both,exclusive:first+second-2*both})[op];
      proof={"첫 신호":first,"둘째 신호":second,"동시에 울림":both};
    }else if(op==="cycles"){
      const cost=b-c;
      value=Math.max(0,Math.floor((a-c)/cost));
      proof={"순소모":cost,"마지막 시작 직전":value?a-(value-1)*cost:null,"완료 후 잔량":a-value*cost};
    }else{
      const n=Math.floor((a+b-1)/b);
      if(op==="posts"){
        value=n+1;proof={"구간 수":n,"구간 길이 상한 합":n*b};
      }else{
        value=({boxes:n,empty:n*b-a,extra:Math.max(0,n-c)})[op];
        proof={"상자 수":n,"전체 자리":n*b,"남는 자리":n*b-a};
      }
    }
    const result={value,proof};
    if(!check(plan,result))throw Error("verification");
    return result;
  }
  function simulated(op,[a,b,c]){
    if(events.includes(op)){
      let n=0;
      for(let t=1;t<=c;t++){
        const hits=Number(t%a===0)+Number(t%b===0);
        n+=Number(op==="both"?hits===2:op==="either"?hits>0:hits===1);
      }
      return n;
    }
    if(op==="cycles"){
      let n=0;
      while(a>=b){a=a-b+c;n++}
      return n;
    }
    let count=0,used=0;
    for(let i=0;i<a;i++){
      if(!used)count++;
      if(++used===b)used=0;
    }
    if(op==="posts")return count+1;
    if(op==="empty")return used?b-used:0;
    if(op==="extra")return Math.max(count-c,0);
    return count;
  }
  function world(plan,legacy=false){
    if(rules[plan.op]?.process)return process.world(plan,legacy);
    const op=plan.op, cases=[];
    const test=x=>{
      const k=simulated(op,x);
      if(solve({...plan,x}).value!==k)throw Error("independent");
      cases.push([x,k]);
    };
    if(events.includes(op)){
      for(let a=1;a<=6;a++)for(let b=1;b<=6;b++)for(const c of [0,1,2,3,5,6,10,12,15,30,31])test([a,b,c]);
    }else if(op==="cycles"){
      for(let b=1;b<=6;b++)for(let c=0;c<b;c++)for(let a=0;a<16;a++)test([a,b,c]);
    }else if(op==="extra"){
      for(let a=0;a<13;a++)for(let b=1;b<=6;b++)for(let c=0;c<5;c++)test([a,b,c]);
    }else{
      for(let a=Number(op==="posts");a<25;a++)for(let b=1;b<=9;b++)test([a,b]);
    }
    return cases;
  }
  return {read,check,solve,world,accepts,formula:plan=>rules[plan.op].formula};
}