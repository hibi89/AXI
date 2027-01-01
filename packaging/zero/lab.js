/* Small integer expression parser and independent small-stock enumerator. */
"use strict";
function counterLab(engine,legacy=false) {
  const alphabet="abcdefgh";
  const total=xs=>xs.reduce((a,b)=>a+b,0);
  const fail=(s="formula")=>{throw new Error(s)};
  const limit=v=>v>=2n**96n||v<=-(2n**96n)?fail("range"):v;
  const number=v=>v===null?null:(Number.isSafeInteger(Number(v))?Number(v):String(v));
  const compare=(a,b)=>{for(let i=0;i<a.length;i++){if(a[i]!==b[i])return a[i]-b[i];}return 0};
  const floor=(a,b)=>a/b-((a<0n)!==(b<0n)&&a%b?1n:0n);
  function compile(s,n){
    if(typeof s!=="string"||s.length>1024||!s.trim())fail();
    const rx=/\s*([a-z]+|[0-9]+|\/\/|[-%*+(),[\]])/y;
    s=s.trim();
    const tokens=[];
    while(rx.lastIndex<s.length){
      const m=rx.exec(s);
      if(!m||tokens.length>=190)fail();
      tokens.push(m[1]);
    }
    let pos=0,nodes=1;
    const peek=()=>tokens[pos],read=()=>tokens[pos++];
    const eat=t=>{if(read()!==t)fail()};
    const charge=n=>{nodes+=n;if(nodes>140)fail()};
    function atom(){
      const t=read();
      if(!t)fail();
      if(t==="-"){charge(2);const a=atom();return x=>-a(x)}
      if(t==="("){const a=expression();eat(")");return a}
      if(/^[0-9]+$/.test(t)){
        if(t.length>1&&t.startsWith("0")||BigInt(t)>=2n**48n)fail();
        charge(1);const v=BigInt(t);return ()=>v;
      }
      if(t.length===1&&alphabet.slice(0,n).includes(t)){
        charge(2);const i=alphabet.indexOf(t);return x=>BigInt(x[i]);
      }
      if(t==="lcm"){
        charge(7);
        eat("(");const a=read();eat(",");const b=read();eat(")");
        if(![a,b].every(v=>v&&v.length===1&&alphabet.slice(0,n).includes(v)))fail();
        return x=>{
          const l=BigInt(x[alphabet.indexOf(a)]),r=BigInt(x[alphabet.indexOf(b)]);
          if(!l||!r)return 0n;
          let u=l,v=r;
          while(v){[u,v]=[v,u%v];}
          return l/u*r;
        };
      }
      if(!["sum","min","max","abs"].includes(t))fail();
      charge(3);eat("(");
      const list=peek()==="[";
      if(list){read();charge(2);}
      const args=[expression()];
      while(peek()===","){read();args.push(expression());}
      if(list)eat("]");
      eat(")");
      if(t==="abs"){
        if(list||args.length!==1)fail();
        return x=>{const v=args[0](x);return v<0n?-v:v};
      }
      if(t==="sum"){
        if(!list)fail();
        return x=>limit(args.reduce((a,f)=>a+f(x),0n));
      }
      if(!list&&args.length<2)fail();
      return x=>args.map(f=>f(x)).reduce((a,b)=>(t==="min"?a<b:a>b)?a:b);
    }
    function product(){
      let f=atom();
      while(["*","//","%"].includes(peek())){
        charge(2);const op=read(),a=f,b=atom();
        f=x=>{const l=a(x),r=b(x);return limit(op==="*"?l*r:op==="//"?floor(l,r):l-floor(l,r)*r)};
      }
      return f;
    }
    function expression(){
      let f=product();
      while(["+","-"].includes(peek())){
        charge(2);const op=read(),a=f,b=product();
        f=x=>limit(op==="+"?a(x)+b(x):a(x)-b(x));
      }
      return f;
    }
    const result=expression();
    if(pos!==tokens.length)fail();
    return result;
  }

  function world(plan) {
    if(plan.op)return engine.counts.world(plan,legacy);
    const {slots,recipes,x}=plan,n=x.length;
    if(n>4||(slots&&total(slots.map(s=>s[1]))>12)||(recipes&&recipes.some(row=>total(row)>12)))return [];
    let vectors=recipes?[...new Map(recipes.map(y=>[y.join(),y])).values()]:[Array(n).fill(0)];
    for(const [mask,q] of slots||[]){
      for(let t=0;t<q;t++){
        const next=new Map();
        for(const v of vectors)for(let i=0;i<n;i++){
          if(mask&(1<<i)){
            const y=v.slice();y[i]++;
            next.set(y.join(),y);
          }
        }
        if(next.size>80)return [];
        vectors=[...next.values()];
      }
    }
    vectors.sort(compare);
    const memo=new Map();
    function exact(x){
      const key=x.join();
      if(memo.has(key))return memo.get(key);
      let answer=0;
      for(const v of vectors){
        if(v.every((c,i)=>c<=x[i])){
          answer=Math.max(answer,1+exact(x.map((a,i)=>a-v[i])));
        }
      }
      memo.set(key,answer);
      return answer;
    }
    const cases=new Map(),max=[0,30,10,5,3][n];
    function expand(x){
      if(x.length===n){cases.set(x.join(),x);return}
      for(let k=0;k<=max;k++)expand(x.concat(k));
    }
    expand([]);
    if(vectors.length>24){
      let i=0;
      for(const key of cases.keys())if(i++>=96)cases.delete(key);
      for(const v of vectors.slice(0,20))cases.set(v.join(),v);
    }else{
      for(const v of vectors)cases.set(v.join(),v);
      for(const v of vectors){const pair=v.map(a=>2*a);cases.set(pair.join(),pair);}
    }
    return [...cases.values()].map(y=>{
      const target=exact(y);
      if(engine.solve({...plan,x:y}).value!==target)fail("independent");
      return [y,target];
    });
  }
  function formula(out){
    if(out.plan.op)return engine.counts.formula(out.plan);
    if(!out.plan.slots)return null;
    const terms=out.proof.cuts.map(({ids,per})=>{
      const v=ids.map(i=>alphabet[i]).join(" + ");
      return (ids.length===1?v:"("+v+")")+(per>1?" // "+per:"");
    });
    return terms.length===1?terms[0]:"min("+terms.join(", ")+")";
  }
  // Domain independent. No plan, question, formula key or real stock are inputs.
  function project(n,train){
    const positive=train.filter(([x,y])=>y>0);
    if(!positive.length)return null;
    let uncovered=train.map((_,i)=>i);
    const terms=[],chosen=[];
    for(let mask=1;mask<1<<n;mask++){
      const ids=Array.from({length:n},(_,i)=>i).filter(i=>mask&(1<<i));
      const sum=x=>ids.reduce((v,i)=>v+x[i],0);
      const cost=Math.min(...positive.map(([x,y])=>Math.floor(sum(x)/y)));
      if(!cost)continue;
      const hits=new Set(uncovered.filter(i=>Math.floor(sum(train[i][0])/cost)===train[i][1]));
      if(!hits.size)continue;
      let label=ids.map(i=>alphabet[i]).join(" + ");
      if(ids.length>1)label="("+label+")";
      if(cost>1)label+=" // "+cost;
      terms.push({mask,label,hits});
    }
    while(uncovered.length){
      if(!terms.length||chosen.length>=16)return null;
      let best=null,coverage=0;
      for(const term of terms){
        const size=uncovered.filter(i=>term.hits.has(i)).length;
        if(size&&(size>coverage||(size===coverage&&term.label.length<best.label.length))){
          best=term;coverage=size;
        }
      }
      if(!best)return null;
      chosen.push(best);
      uncovered=uncovered.filter(i=>!best.hits.has(i));
    }
    const labels=chosen.sort((u,v)=>u.mask-v.mask).map(t=>t.label);
    return labels.length===1?labels[0]:"min("+labels.join(", ")+")";
  }
  function induce(cases){
    const train=cases.filter((_,i)=>i%5!==2),audit=cases.filter((_,i)=>i%5===2);
    const info={status:"insufficient",training:train.length,validation:audit.length,
                examined:0,counterexamples:0,formula:null,method:null};
    if(audit.length<4||new Set(train.map(r=>r[1])).size<2)return info;
    const n=train[0][0].length,basis=project(n,train);
    const probes=[],options=new Set([...(basis?[basis]:[]),...(AX_DATA.pool[n]||[])]);
    for(const raw of options){
      info.examined++;
      let p;
      try{p=compile(raw,n)}catch(_){continue}
      const wrong=([x,v])=>{try{return p(x)!==BigInt(v)}catch(_){return true}};
      if(probes.some(wrong))continue;
      const fault=train.find(wrong);
      if(fault){probes.push(fault);info.counterexamples++;continue}
      info.method=raw===basis?"projection":"arithmetic";
      if(audit.some(wrong)){
        info.status="validation_rejected";return info;
      }
      info.status="validated_samples";info.formula=raw;
      return info;
    }
    info.status="no_match";return info;
  }
  function run(out,sources) {
    if(!Array.isArray(sources)||sources.length>6)fail();
    const {plan}=out,{x,names}=plan;
    const cases=world(plan),microcases=cases.length;
    const induced=induce(cases);
    if(induced.formula){
      let predicted=null;
      try{predicted=number(compile(induced.formula,x.length)(x))}catch(_){}
      if(predicted!==out.value){induced.status="current_rejected";induced.formula=null;}
    }
    const active=reconstruct(plan,engine,cases,induced,compile);
    if(!cases.some(([y])=>!compare(y,x)))cases.push([x,out.value]);
    const collisions=new Map();
    const predictions=sources.map((raw,index)=>{
      let p;
      try{p=compile(raw,x.length)}catch(_){return {status:"invalid"}}
      let errors=0,counterexample=null,predicted=null;
      for(const [y,actual] of cases){
        let got=null;
        try{got=number(p(y))}catch(_){}
        if(!compare(y,x))predicted=got;
        if(got!==actual){
          errors++;
          if(!counterexample)counterexample={x:y,predicted:got,actual};
          if(got!==null){
            const key=y.join()+":"+got;
            if(!collisions.has(key))collisions.set(key,{x:y,predicted:got,actual,candidates:[]});
            collisions.get(key).candidates.push(index+1);
          }
        }
      }
      return {status:errors?"refuted":"consistent_on_samples",errors,counterexample,predicted};
    });
    const repeated=[...collisions.values()].filter(r=>r.candidates.length>=2);
    repeated.sort((a,b)=>b.candidates.length-a.candidates.length||total(a.x)-total(b.x)||compare(a.x,b.x)||(BigInt(a.predicted)<BigInt(b.predicted)?-1:1));
    const shared=repeated[0]||null;
    if(shared)shared.certificate=engine.solve({...plan,x:shared.x});
    const extra=plan.op==="flow"?{sequence:inferLine(cases.slice(0,microcases))}:{};
    if(plan.op==="flow"&&!legacy)extra.boundary_probes=microcases-121;
    return {microcases,tested:cases.length,predictions,shared,induced,active,...extra,
            shared_cases:new Set(repeated.map(c=>c.x.join())).size,
            unanimous_cases:repeated.filter(c=>c.candidates.length===sources.length).length,
            replacement:formula(out),symbols:names.map((v,i)=>alphabet[i]+" = "+v)};
  }
  return {run,compile};
}