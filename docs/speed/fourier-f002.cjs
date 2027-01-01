"use strict";
// SPEED-01 F002. Pure JS, no filesystem or network input. node fourier.cjs
function simulate() {
  const P=24, N=16, W=8*P, T=24*24, trials=40;
  const kinds=["exact","jitter","smooth","transition","switch","random"];
  const methods=["demand","last24","phase","triangle","fourier3","fourier6","markov","adaptive","simple"];
  const round=x=>Math.round(1e4*x)/1e4;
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
    for(let t=0;t<W+T;t++){
      let v;
      if(kind==="exact") v=order[t%P];
      if(kind==="jitter") v=rng()<0.15?pick(N):Math.floor(((t+P+pick(3)-1)%P)/2);
      if(kind==="smooth"){
        const w=labels.map((_,i)=>Math.exp(3*Math.cos(2*Math.PI*(t/P-i/N))));
        let r=rng()*w.reduce((a,b)=>a+b);
        v=w.findIndex(x=>(r-=x)<=0);
      }
      if(kind==="transition") v=rng()<0.85?(last+1)%N:pick(N);
      if(kind==="switch") v=order[t<(W+T/2)?t%P:(t+7)%17];
      if(kind==="random") v=pick(N);
      last=v;stream.push(labels[v]);
    }
    return stream;
  }
  const best=a=>a.reduce((k,v,i)=>v>a[k]+1e-9?i:k,0);
  const rows=[];
  for(const kind of kinds) for(let trial=0;trial<trials;trial++){
    const x=series(83001+trial,kind), cache=[];
    const counts=methods.map(()=>[0,0,0]); // demand misses, prefetched, useful
    const history=[],net=Array(7).fill(0);
    const hist=Array.from({length:P},()=>new Int32Array(N));
    const next=Array.from({length:N},()=>new Int32Array(N));
    for(let t=0;t<W+T;t++){
      if(t>=W){
        const guess={demand:-1,last24:x[t-P],markov:best(next[x[t-1]])};
        for(const [method,w] of Object.entries(weights)){
          const scores=new Float64Array(N);
          for(let d=0;d<P;d++){
            const a=hist[(t+d)%P];
            for(let j=0;j<N;j++) scores[j]+=a[j]*w[d];
          }
          guess[method]=best(scores);
        }
        // Demand is revealed only after predicting. Prefetch never evicts a demand page.
        const choose=ids=>{
          const i=ids.reduce((k,j)=>net[j]>net[k]?j:k,0);
          return net[i]>=24?guess[methods[i]]:-1;
        };
        guess.adaptive=choose([1,2,3,6,4,5]);
        guess.simple=choose([1,2,3,6]);
        const delta=methods.slice(0,7).map(m=>{
          const v=guess[m];
          return v<0||cache.includes(v)?0:(v===x[t]?6:-2);
        });
        history.push(delta);
        const old=history.length>96?history.shift():null;
        delta.forEach((a,i)=>net[i]+=a-(old?old[i]:0));
        const miss=!cache.includes(x[t]);
        methods.forEach((m,i)=>{
          const a=counts[i],v=guess[m];
          a[0]+=+miss;
          if(v>=0&&!cache.includes(v)){a[1]++;a[2]+=+(v===x[t]);}
        });
        hist[t%P][x[t-W]]--;
        next[x[t-W]][x[t-W+1]]--;
      }
      hist[t%P][x[t]]++;
      if(t)next[x[t-1]][x[t]]++;
      const pos=cache.indexOf(x[t]);if(pos>=0)cache.splice(pos,1);
      cache.unshift(x[t]);if(cache.length>4)cache.pop();
    }
    for(const [miss,pre,hit] of counts) if(hit>miss||pre<hit||miss!==counts[0][0]) throw Error("accounting");
    rows.push([kind,trial,...counts]);
  }
  const summary={};
  for(const kind of kinds){
    const batch=rows.filter(r=>r[0]===kind);
    summary[kind]={};
    methods.forEach((m,i)=>{
      const records=batch.map(r=>r[i+2]);
      const sum=j=>records.reduce((a,r)=>a+r[j],0);
      const misses=sum(0),pre=sum(1),hits=sum(2);
      const time=cost=>round(1+(8*(misses-hits)+cost*pre)/(T*trials));
      const paired=records.map(([a,b,c])=>100*(8*c-2*b)/(T+8*a)).sort((a,b)=>a-b);
      summary[kind][m]={misses,pre,hits,extra:pre-hits,mean:[time(0),time(2),time(8)],
        gainPct:round(100*(8*hits-2*pre)/(T*trials+8*misses)),
        gainMedian:round((paired[19]+paired[20])/2),gainP05:round(paired[1]),
        gainP95:round(paired[37]),wins:paired.filter(v=>v>0).length};
    });
  }
  return {P,N,W,T,trials,methods,summary,rows};
}
if(typeof module!=="undefined"&&require.main===module)console.log(JSON.stringify(simulate()));
