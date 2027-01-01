/* Independent browser process interpreter. The language tables come from Python. */
"use strict";
function processRules(rules) {
  const valid=n=>Number.isSafeInteger(n)&&n>=0&&n<=1e12;
  function need(test,reason="process_range"){
    if(!test)throw Error(reason);
  }
  function limits(op,x){
    const [a,b,c,d]=x;
    need(x.every(valid));
    if(op==="play"&&x.length===1){need(a>0);return}
    need(b>0);
    if(op==="pages")need((c??1)<b,"overlap");
    if(op==="dial")need(c<b,"marker");
    if(op==="play")need(b>=2);
    if(op==="shift")need(b+c<=1e12);
    if(op==="growth")need(a<=36&&b<=1000,"growth");
    if(op==="stairs")need(a<=55&&b>=2&&b<=55,"stairs");
    if(op==="tank")need(d<=10000&&b<=1e8&&c<=1e8,"tank");
  }
  function scalar(op,x){
    limits(op,x);
    let [a,b=2,c=1,d]=x;
    switch(op){
      case "pack":return Math.ceil(a/b);
      case "wait":return (b-a%b)%b;
      case "pages":return a===0?0:Math.max(1,Math.ceil((a-c)/(b-c)));
      case "growth":{
        let total=0;
        for(let i=0;i<a;i++){
          total=total*b+1;
          need(valid(total),"growth");
        }
        return total;
      }
      case "shift":return Math.floor(a/(b+c))*b+Math.min(b,a%(b+c));
      case "dial":return (a+c)%b;
      case "play":{
        let rounds=0;
        while(a>1){a=Math.ceil(a/b);rounds++}
        return rounds;
      }
      case "tank":{
        const delta=c-b,k=d?Math.max(a+d*delta,c,c+(d-1)*delta):a;
        need(valid(k),"tank");
        return k;
      }
      case "stairs":{
        const trace=[1];
        for(let i=1;i<=a;i++)trace.push(trace[i-1]+(trace[i-b]||0));
        return trace[a];
      }
      default:throw Error("flow");
    }
  }
  function choose(n,r){
    let total=1n;
    for(let i=1;i<=r;i++)total=total*BigInt(n+1-i)/BigInt(i);
    return total;
  }
  function ways(a,b){
    let total=0n;
    for(let j=0;j*b<=a;j++)total+=choose(a-(b-1)*j,j);
    return Number(total);
  }
  function checkStep(op,x,k){
    if(!valid(k))return false;
    limits(op,x);
    const [a,b=2,c=1,d]=x;
    switch(op){
      case "pack":return BigInt(k-1)*BigInt(b)<BigInt(a)&&BigInt(a)<=BigInt(k)*BigInt(b);
      case "wait":return k<b&&(a+k)%b===0;
      case "pages":{
        if(!a||!k)return a===0&&k===0;
        const cover=n=>BigInt(b)+BigInt(n-1)*BigInt(b-c);
        return (k===1?0n:cover(k-1))<BigInt(a)&&BigInt(a)<=cover(k);
      }
      case "growth":return b===1?k===a:BigInt(k)*BigInt(b-1)+1n===BigInt(b)**BigInt(a);
      case "shift":return k+Math.floor(a/(b+c))*c+Math.max(0,a%(b+c)-b)===a;
      case "dial":return k<b&&(k+b-c)%b===a%b;
      case "play":return a<=1?k===0:k>0&&k<=40&&BigInt(b)**BigInt(k-1)<BigInt(a)&&BigInt(a)<=BigInt(b)**BigInt(k);
      case "tank":{
        let level=a;
        for(let i=0;i<d;i++)level+=c-Math.min(level,b);
        return k===level;
      }
      case "stairs":return k===ways(a,b);
      default:return false;
    }
  }
  function execution({op,x,steps}){
    if(op!=="flow")return [[rules[op].title,op,x.slice(1)]];
    return steps.map(([label,kind,params],i)=>[(i+1)+"단계 "+label,kind,params]);
  }
  function check(plan,{value,proof}){
    if(!valid(value)||!proof||Array.isArray(proof)||typeof proof!=="object")return false;
    const work=execution(plan);
    if(!work.length||Object.keys(proof).length!==2*work.length)return false;
    let previous=plan.x[0];
    for(const [name,kind,params] of work){
      const k=proof[name+" 결과"];
      if(proof[name+" 입력"]!==previous||!checkStep(kind,[previous,...params],k))return false;
      previous=k;
    }
    return previous===value;
  }
  function solve(plan){
    let value=plan.x[0];
    const proof={};
    for(const [name,kind,params] of execution(plan)){
      proof[name+" 입력"]=value;
      value=scalar(kind,[value,...params]);
      proof[name+" 결과"]=value;
    }
    need(check(plan,{value,proof}),"verification");
    return {value,proof};
  }
  function read(s){
    let plan=null;
    if(s.startsWith("흐름")){
      const terms=s.split("|").map(e=>e.trim());
      const first=terms.shift().match(/^흐름\s*:\s*([0-9]{1,13})$/u);
      need(first&&terms.length>=1&&terms.length<=6,"flow");
      let days=0;
      const stages=rules.flow.stages;
      const steps=terms.map(term=>{
        const [label,...args]=term.split(/\s+/u);
        need(Object.hasOwn(stages,label),"flow");
        const [kind,size]=stages[label];
        need(args.length===size&&args.every(z=>/^[0-9]{1,13}$/.test(z)),"flow");
        const params=args.map(Number);
        need(params.every(z=>z<=1e6));
        if(kind==="tank")days+=params[2];
        return [label,kind,params];
      });
      need(days<=1200,"flow_budget");
      plan={op:"flow",x:[Number(first[1])],steps};
    }else{
      for(const [op,rule] of Object.entries(rules)){
        if(!rule.process)continue;
        for(const [idx,pattern] of rule.patterns.entries()){
          const m=s.match(new RegExp("^(?:"+pattern+")$","u"));
          if(!m)continue;
          const v=m.slice(1).map(Number);
          const x=idx===0&&rule.order?rule.order.map(i=>v[i]):v;
          plan={op,x};break;
        }
        if(plan)break;
      }
    }
    if(!plan)return null;
    plan.names=rules[plan.op].names;
    plan.units=plan.x.map(()=>null);
    solve(plan);
    return plan;
  }
  function simulated(kind,[a,b=2,c=1,d]){
    switch(kind){
      case "pack":return Math.ceil(a/b);
      case "wait":return Math.ceil(a/b)*b-a;
      case "pages":return Number(a>0)+Math.max(0,Math.ceil((a-b)/(b-c)));
      case "play":{
        let n=0,limit=1n;
        while(limit<BigInt(a)){limit*=BigInt(b);n++}
        return n;
      }
      case "dial":return a+c-Math.floor((a+c)/b)*b;
      case "tank":
        for(let i=0;i<d;i++)a=Math.max(0,a-b)+c;
        return a;
      case "growth":{
        let total=0;
        for(let i=0;i<a;i++)total+=b**i;
        return total;
      }
      case "stairs":return ways(a,b);
      case "shift":{
        if(a>2048)return a-Math.floor(a/(b+c))*c-Math.max(0,a%(b+c)-b);
        let total=0;
        for(let i=0;i<a;i++)total+=Number(i%(b+c)<b);
        return total;
      }
      default:throw Error("flow");
    }
  }
  function world(plan,legacy=false){
    const values=[],range=(n,from=0)=>Array.from({length:n-from},(_,i)=>i+from);
    function observe(x){
      const trial={...plan,x};
      let k=x[0];
      for(const [,kind,params] of execution(trial))k=simulated(kind,[k,...params]);
      need(solve(trial).value===k,"independent");
      values.push([x,k]);
    }
    const expand=(x,...axes)=>{
      if(!axes.length){observe(x);return}
      const [first,...rest]=axes;
      for(const a of first)expand([...x,a],...rest);
    };
    switch(plan.op){
      case "flow":
        expand([],range(97));
        for(const n of [128,256,512,1000,4096,65536,100003,999983])
          for(const delta of [-1,0,1])observe([n+delta]);
        if(!legacy)for(const n of reversePoints(plan.steps,values))observe([n]);
        break;
      case "play":expand([],range(65,1));break;
      case "growth":expand([],range(8),range(6,1));break;
      case "stairs":expand([],range(14),range(7,2));break;
      case "wait":expand([],range(16),range(9,1));break;
      case "pages":expand([],range(18),range(8,2));break;
      case "shift":expand([],range(15),range(5,1),range(4));break;
      case "tank":expand([],[0,1,3,8],range(5,1),range(4),[0,1,2,4,7]);break;
      case "dial":
        for(const a of range(12))for(const b of range(7,1))expand([a,b],range(b));
        break;
      default:throw Error("flow");
    }
    return values;
  }
  return {read,solve,check,world};
}

function extrapolate(program,n){
  const {initial,start,period,delta}=program;
  if(n<initial.length)return initial[n];
  const index=BigInt(n-start),size=BigInt(period);
  const v=BigInt(initial[start+Number(index%size)])+(index/size)*BigInt(delta);
  // A rejected extrapolation may be negative. Preserve the signed witness.
  // It can never replace the nonnegative result of the independent check.
  return Number.isSafeInteger(Number(v))?Number(v):v.toString();
}

function inferLine(samples){
  const ys=samples.slice(0,65).map(r=>r[1]);
  for(let start=0;start<=8;start++){
    for(let period=1;period<=Math.floor((ys.length-start)/3);period++){
      const delta=ys[start+period]-ys[start];
      let ok=true;
      for(let i=start+period;i<ys.length;i++)if(ys[i]-ys[i-period]!==delta){ok=false;break}
      if(!ok)continue;
      const program={start,period,delta,initial:ys.slice(0,start+period)};
      for(const [[n],actual] of samples.slice(65)){
        const predicted=extrapolate(program,n);
        if(predicted!==actual)return {status:"rejected",at:n,predicted,actual};
      }
      return {status:"checked",...program};
    }
  }
  return {status:"no_match"};
}

function reversePoints(steps,original){
  function endpoints(op,[b,c=0,days],k,high){
    if(op==="wait"||op==="dial"){
      if(k>=b)return null;
      const a=op==="wait"?-k:k-c;
      return (a+b)%b+(high?b:0);
    }
    if(op==="play"){
      if(k>40)return null;
      return high?b**k:k?b**(k-1)+1:0;
    }
    if(op==="tank"){
      if(!days)return k;
      const delta=c-b,floor=c+Math.max(0,(days-1)*delta);
      if(k<floor)return null;
      return k===floor&&!high?0:k-days*delta;
    }
    if(!k)return 0;
    if(op==="pack")return high?k*b:(k-1)*b+1;
    if(op==="pages")return high?c+k*(b-c):k===1?1:c+(k-1)*(b-c)+1;
    if(op==="shift")return k+Math.floor((high?k:k-1)/b)*c;
    throw Error("flow");
  }
  function thresholds(op,[b,c,d]){
    if(op==="shift")return [b,b+c,2*b+c];
    if(op==="dial")return [b-c,b,2*b-c];
    if(op==="tank")return [b,c,b+Math.max(0,b-c)*Math.max(0,d-1)];
    if(op==="pages")return [b,2*b-c,3*b-2*c];
    if(op==="play")return [b,b*b,b**3];
    return [b,2*b,3*b];
  }
  const chosen=new Set();
  const legal=n=>Number.isSafeInteger(n)&&n>=0&&n<=1e9;
  for(const [i,[,op,params]] of steps.entries()){
    for(const b of thresholds(op,params))for(const k of [b-1,b,b+1]){
      if(!legal(k))continue;
      for(const high of [false,true]){
        let n=k;
        for(let j=i-1;j>=0&&legal(n);j--)n=endpoints(steps[j][1],steps[j][2],n,high);
        if(legal(n))for(const v of [n-1,n,n+1])if(legal(v))chosen.add(v);
      }
    }
  }
  for(const [[n]] of original)chosen.delete(n);
  return [...chosen].sort((a,b)=>a-b);
}
