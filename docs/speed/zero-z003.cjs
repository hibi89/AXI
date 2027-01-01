"use strict";
// AX ZERO Z003. Costs are synthetic; nothing is read from a device.
function experiment() {
 const P=24,N=16,W=192,T=4096,trials=40;
 const kinds=["exact","jitter","smooth","transition","switch","random"];
 const checkpoints=[32,64,128,256,512,1024,2048,4096];
 const candidates=["cache","last24","phase","triangle","fourier3","fourier6","markov"];
 const configs=[[2,1,true],[2,1,"freeze"]];
 const round=n=>Math.round(n*10000)/10000;
  function kernel(k) {
    return Array.from({length:P},(_,d)=>{
      let s=1;
      for(let i=1;i<=k;i++) s+=2*Math.cos(2*Math.PI*i*d/P);
      return s/P;
    });
  }
  const weights={
    phase:Array.from({length:P},(_,i)=>+(i===0)),
    triangle:Array.from({length:P},(_,i)=>Math.max(0,3-Math.min(i,P-i))/9),
    fourier3:kernel(3),fourier6:kernel(6)
  };
  function series(seed,kind) {
    let z=seed>>>0;
    const rng=()=>((z=(Math.imul(1664525,z)+1013904223)>>>0)/4294967296);
    const pick=n=>Math.floor(rng()*n);
    const labels=Array.from({length:N},(_,i)=>i);
    for(let i=N-1;i>0;i--){const j=pick(i+1);[labels[i],labels[j]]=[labels[j],labels[i]];}
    const order=Array.from({length:P},()=>pick(N));
    const stream=[];
    let last=pick(N);
    for(let t=0;t<T;t++){
      let v;
      if(kind==="exact") v=order[t%P];
      if(kind==="jitter") v=rng()<0.15?pick(N):Math.floor(((t+P+pick(3)-1)%P)/2);
      if(kind==="smooth"){
        const w=labels.map((_,i)=>Math.exp(3*Math.cos(2*Math.PI*(t/P-i/N))));
        let r=rng()*w.reduce((a,b)=>a+b);
        v=w.findIndex(x=>(r-=x)<=0);
      }
      if(kind==="transition") v=rng()<0.85?(last+1)%N:pick(N);
      if(kind==="switch") v=order[t<T/2?t%P:(t+7)%17];
      if(kind==="random") v=pick(N);
      last=v;stream.push(labels[v]);
    }
    return stream;
  }
  const best=a=>a.reduce((k,v,i)=>v>a[k]+1e-9?i:k,0);

 function trace(seed,kind){
   const x=series(seed,kind), cache=[],events=[];
   const hist=Array.from({length:P},()=>new Int32Array(N));
   const next=Array.from({length:N},()=>new Int32Array(N));
   for(let t=0;t<T;t++){
     const guess={cache:-1,last24:t<P?-1:x[t-P],markov:t>1?best(next[x[t-1]]):-1};
     for(const [method,w] of Object.entries(weights)){
       const scores=new Float64Array(N);
       for(let d=0;d<P;d++){
         const a=hist[(t+d)%P];
         for(let j=0;j<N;j++) scores[j]+=a[j]*w[d];
       }
       guess[method]=t<P?-1:best(scores);
     }
     const miss=!cache.includes(x[t]);
     events.push([+miss,candidates.map(m=>{
       const v=guess[m];return v<0||cache.includes(v)?0:v===x[t]?1:-1;
     })]);
     if(t>=W){
       hist[t%P][x[t-W]]--;
       next[x[t-W]][x[t-W+1]]--;
     }
     hist[t%P][x[t]]++;
     if(t)next[x[t-1]][x[t]]++;
     const pos=cache.indexOf(x[t]);if(pos>=0)cache.splice(pos,1);
     cache.unshift(x[t]);if(cache.length>4)cache.pop();
   }
   return events;
 }
 function replay(events,io,scale,adaptive){
   const total=Array(7).fill(0),used=Array(7).fill(0),curve=[];
   let wait=0,gap=0,active=0,pick=0,overhead=0,served=0,changes=0,rollbacks=0,block=[],last=0;
   const q=(a,p)=>a.slice().sort((a,b)=>a-b)[Math.ceil(a.length*p)-1];
   const sum=a=>a.reduce((s,v)=>s+v,0);
   for(let t=0;t<T;t++){
     const [miss,p]=events[t];
     // The policy is frozen before the current request. Only offline scoring sees other paths.
     const costs=p.map(v=>1+8*(miss-+(v===1))+io*+(v!==0));
     if(costs.some(c=>c<1))throw Error("bad demand trace");
     for(let i=0;i<7;i++) total[i]+=costs[i];
     served+=costs[active];used[active]++;
     const frozen=adaptive==="freeze"&&t>=128;
     const explore=!frozen&&wait===0;
     overhead+=scale*(0.01+(explore?0.15:0)+(active?0.04:0));
     if(!frozen)block.push(costs);
     if(block.length===64&&!frozen){
       const column=i=>block.map(v=>v[i]);
       const baseline=column(0);
       const eligible=i=>{
         const b=column(i);
         return sum(b)<sum(baseline) && q(b,.5)<=.95*q(baseline,.5) && q(b,.95)<=q(baseline,.95);
       };
       const prior=active;
       if(active&&!eligible(active))active=0;
       if(!explore){
         if((t+1)%128===0)wait--;
       }else if((t+1)%128===64){
         pick=0;
         for(let j=1;j<7;j++)if(eligible(j)&&sum(column(j))<sum(column(pick)))pick=j;
       }else if(pick&&eligible(pick)&&sum(column(pick))+scale*8<sum(column(active))){
         active=pick;
       }
       if(adaptive&&explore&&(t+1)%128===0){
         gap=active?0:Math.min(8,gap*2+1);wait=gap;
       }
       if(prior!==active){
         overhead+=scale*8;changes++;
         if(!active)rollbacks++;
       }
       block=[];
     }
     if(checkpoints.includes(t+1)){
       curve.push([round(total[0]),round(served+overhead),round(overhead),round(total[0]-last)]);
       last=total[0];
     }
   }
   return {curve,total,used,changes,rollbacks};
 }
 const raw=[],summary={};
 for(const kind of kinds){
   const batches=configs.map(()=>[]);
   for(let i=0;i<trials;i++){
     const e=trace(103001+i,kind);
     configs.forEach(([io,scale,adaptive],j)=>{
       const row=replay(e,io,scale,adaptive);batches[j].push(row);
       if(j<2)raw.push([kind,103001+i,j,row]);
     });
   }
   summary[kind]=batches.map(batch=>{
     const sum=fn=>batch.reduce((s,r)=>s+fn(r),0);
     const curve=checkpoints.map((n,j)=>{
       const a=sum(r=>r.curve[j][0]),b=sum(r=>r.curve[j][1]);
       const elapsed=sum(r=>r.curve[j][1]-(j?r.curve[j-1][1]:0));
       const gain=batch.map(r=>100*(1-r.curve[j][1]/r.curve[j][0])).sort((a,b)=>a-b);
       return {n,cache:round(a/(n*trials)),auto:round(b/(n*trials)),gain:round(100*(1-b/a)),
         intervalGain:round(100*(1-elapsed/sum(r=>r.curve[j][3]))),win:gain.filter(x=>x>0).length,
         p05:round(gain[1]),p95:round(gain[37])};
     });
     return {curve,fixed:candidates.map((_,i)=>round(sum(r=>r.total[i])/(T*trials))),
       used:candidates.map((_,i)=>sum(r=>r.used[i])),changes:sum(r=>r.changes),rollbacks:sum(r=>r.rollbacks)};
   });
 }
 return {candidates,configs,checkpoints,summary,raw};
}
if(typeof module!=="undefined"&&require.main===module) console.log(JSON.stringify(experiment()));
