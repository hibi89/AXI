/* Query "is one possible?" only. A candidate must reproduce every small world. */
function reconstruct(plan,engine,cases,induced,compile){
  if(!cases.length||plan.op||plan.x.length>4)return null;
  const n=plan.x.length,alphabet="abcdefgh";
  const sum=x=>x.reduce((a,b)=>a+b,0);
  const lower=(x,y)=>x.every((a,i)=>a<=y[i]);
  const cmp=(x,y)=>{for(let i=0;i<n;i++)if(x[i]!==y[i])return x[i]-y[i];return 0};
  const inc=(x,i,d)=>{const y=x.slice();y[i]+=d;return y};
  const size=mask=>mask.toString(2).replace(/0/g,"").length;
  function membership(){
    const steps=(plan.slots||[]).flatMap(([mask,q])=>Array(q).fill(mask)).sort((a,b)=>size(a)-size(b));
    const cache=new Map();
    function consume(j,x){
      if(j===steps.length)return true;
      const key=j+":"+x.join();
      if(cache.has(key))return cache.get(key);
      const answer=x.some((v,i)=>v>0&&(steps[j]&(1<<i))&&consume(j+1,inc(x,i,-1)));
      if(cache.size<32768)cache.set(key,answer);
      return answer;
    }
    return x=>plan.recipes?plan.recipes.some(row=>lower(row,x)):consume(0,x);
  }
  function learn(dim,possible,trace){
    const tested=new Map();
    function query(x){
      const id=x.join();
      if(!tested.has(id)){
        if(tested.size>=2500)throw Error("budget");
        trace.push(x.slice());
        tested.set(id,possible(x));
      }
      return tested.get(id);
    }
    let work=[Array(dim).fill(12)];
    const frontier=[];
    while(work.length){
      const top=work.sort(cmp).at(-1);
      if(!query(top)){work.pop();continue}
      const x=top.slice();
      for(let i=0;i<dim;i++){
        let lo=-1,hi=x[i];
        while(lo+1<hi){
          x[i]=Math.floor((lo+hi)/2);
          if(query(x))hi=x[i];else lo=x[i];
        }
        x[i]=hi;
      }
      if(!sum(x)||sum(x)>12||frontier.length>=80)return null;
      frontier.push(x);
      const left=new Map();
      for(const box of work){
        if(!lower(x,box))left.set(box.join(),box);
        else x.forEach((v,j)=>{
          if(v){const y=box.slice();y[j]=v-1;left.set(y.join(),y);}
        });
      }
      const rest=[...left.values()];
      work=rest.filter(x=>!rest.some(y=>x!==y&&lower(x,y)));
    }
    if(!frontier.length)return null;
    frontier.sort(cmp);
    const report={queries:tested.size,minima:frontier.length};
    const groups=[];
    let valid=true;
    for(let mask=1;mask<1<<dim;mask++){
      const amount=Math.min(...frontier.map(row=>sum(row.filter((v,i)=>mask&(1<<i)))));
      const fixed=sum(groups.filter(([s])=>!(s&~mask)).map(row=>row[1]));
      if(amount<fixed){valid=false;break}
      if(amount>fixed)groups.push([mask,amount-fixed]);
    }
    if(valid&&groups.length){
      let support=[Array(dim).fill(0)];
      outer:for(const [mask,q] of groups){
        for(let i=0;i<q;i++){
          const next=new Map();
          for(const x of support)for(let j=0;j<dim;j++){
            if(mask&(1<<j)){const y=inc(x,j,1);next.set(y.join(),y);}
          }
          support=[...next.values()];
          if(support.length>80)break outer;
        }
      }
      if(JSON.stringify(support.sort(cmp))===JSON.stringify(frontier)){
        return {...report,kind:"slots",rows:groups};
      }
    }
    return frontier.length===2?{...report,kind:"recipes",rows:frontier}:null;
  }
  const trace=[];
  let active;
  try{active=learn(n,membership(),trace)}
  catch(e){if(e.message==="budget")return null;throw e}
  if(!active)return null;
  const predict=x=>engine.solve({names:alphabet.slice(0,n).split(""),x,[active.kind]:active.rows}).value;
  if(!cases.every(([x,y])=>predict(x)===y)||predict(plan.x)!==engine.solve(plan).value)return null;
  if(induced.formula){
    const candidate=compile(induced.formula,n);
    for(const x of trace.sort((x,y)=>sum(x)-sum(y)||cmp(x,y))){
      let predicted=null;
      try{predicted=Number(candidate(x))}catch(_){}
      const actual=predict(x);
      if(actual!==predicted){
        if(engine.solve({...plan,x}).value!==actual)throw Error("frontier");
        induced.status="probe_rejected";induced.formula=null;
        induced.failure={x,predicted,actual};
        break;
      }
    }
  }
  return active;
}