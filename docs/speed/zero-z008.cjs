"use strict";
// AX ZERO Z008. Costs are synthetic; nothing is read from a device.
function experiment() {
 const P=24,N=16,W=192,T=4096,trials=40;
 const kinds=["exact","random","late16","hidden","noise","change","fake","skew"];
 const periods=[6,9,14,18,21,25,28,33,39,47];
 const checkpoints=[32,64,128,256,512,1024,2048,4096];
 const candidates=["cache","last24","phase","triangle","fourier3","fourier6","markov"];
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
  function series(seed,kind,length) {
    let z=seed>>>0;
    const rng=()=>((z=(Math.imul(1664525,z)+1013904223)>>>0)/4294967296);
    const pick=n=>Math.floor(rng()*n);
    const labels=Array.from({length:N},(_,i)=>i);
    for(let i=N-1;i>0;i--){const j=pick(i+1);[labels[i],labels[j]]=[labels[j],labels[i]];}
    const order=Array.from({length:P},()=>pick(N));
    const stream=[],p=periods[seed%10],q=periods[(seed+3)%10];
    const table=Array.from({length:48},()=>pick(N)),other=Array.from({length:48},()=>pick(N));
    let bait=[];
    let last=pick(N);
    for(let t=0;t<length;t++){
      let v;
      if(kind==="hidden")v=table[t%p];
      if(kind==="noise")v=rng()<.08?pick(N):table[t%p];
      if(kind==="change")v=t<2048?table[t%p]:other[t%q];
      if(kind==="fake"){if(t%128===0)bait=Array.from({length:32},()=>pick(N));v=t%128<64?pick(N):bait[t%32];}
      if(kind==="skew")v=rng()<.75?0:pick(N);
      if(kind==="short") v=order[t%17];
      if(kind==="exact") v=order[t%P];
      if(kind==="jitter") v=rng()<0.15?pick(N):Math.floor(((t+P+pick(3)-1)%P)/2);
      if(kind==="smooth"){
        const w=labels.map((_,i)=>Math.exp(3*Math.cos(2*Math.PI*(t/P-i/N))));
        let r=rng()*w.reduce((a,b)=>a+b);
        v=w.findIndex(x=>(r-=x)<=0);
      }
      if(kind==="transition") v=rng()<0.85?(last+1)%N:pick(N);
      if(kind==="switch") v=order[t<T/2?t%P:(t+7)%17];
      if(kind==="late") v=t<T/2?pick(N):order[t%P];
      if(kind==="late16") v=t<1536?pick(N):t%16;
      if(kind==="shifted") v=t<1280+seed%1536?pick(N):order[t%24];
      if(kind==="random") v=pick(N);
      last=v;stream.push(labels[v]);
    }
    return stream;
  }
  const best=a=>a.reduce((k,v,i)=>v>a[k]+1e-9?i:k,0);

 function trace(seed,kind,length=T){
   const x=series(seed,kind,length), cache=[],events=[];
   const hist=Array.from({length:P},()=>new Int32Array(N));
   const next=Array.from({length:N},()=>new Int32Array(N));
   for(let t=0;t<length;t++){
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
     }),+(t>=24&&x[t]===x[t-24]),+(t>=17&&x[t]===x[t-17]),cache.slice()]);
     if(t>=W){
       hist[t%P][x[t-W]]--;
       next[x[t-W]][x[t-W+1]]--;
     }
     hist[t%P][x[t]]++;
     if(t)next[x[t-1]][x[t]]++;
     const pos=cache.indexOf(x[t]);if(pos>=0)cache.splice(pos,1);
     cache.unshift(x[t]);if(cache.length>4)cache.pop();
   }
   return {events,x};
 }

 const sum=a=>a.reduce((s,x)=>s+x,0);
 const quant=(a,p)=>a.slice().sort((a,b)=>a-b)[Math.ceil(p*a.length)-1];
 const group=a=>sum(a.map(v=>v[2]))>=90?"repeat24":sum(a.map(v=>v[3]))>=90?"repeat17":"other";
 function profile(events,io){
   const blocks=[];
   for(let j=0;j<events.length;j+=64){
     const rows=events.slice(j,j+64);
     const times=candidates.map((_,i)=>rows.map(([miss,p])=>1+8*(miss-+(p[i]===1))+io*+(p[i]!==0)));
     const cost=times.map(sum);
     const ok=times.map((a,i)=>cost[i]<cost[0]&&quant(a,.5)<=.95*quant(times[0],.5)&&quant(a,.95)<=quant(times[0],.95));
     const choice=cost.reduce((b,c,i)=>ok[i]&&c<cost[b]?i:b,0);
     const slow=times.map(a=>[quant(a.slice(4,34),.5),quant(a.slice(34),.5)]);
     blocks.push({cost,ok,choice,slow,tag:j%128===64?group(events.slice(j-64,j+64)):null});
   }
   return blocks;
 }

 // Centered one-hot power spectrum. 128-point radix-2 FFT, no ordinal encoding.
 const lags=Array.from({length:44},(_,i)=>i+5);
 const tw=Array.from({length:128},(_,i)=>[Math.cos(-2*Math.PI*i/128),Math.sin(-2*Math.PI*i/128)]);
 function fft(re,im){
   for(let i=1,j=0;i<128;i++){
     let bit=64;while(j&bit){j^=bit;bit>>=1;}j^=bit;
     if(i<j)[re[i],re[j]]=[re[j],re[i]];
   }
   for(let n=2;n<=128;n*=2)for(let start=0;start<128;start+=n)for(let j=0;j<n/2;j++){
     const a=start+j,b=a+n/2,w=tw[j*128/n];
     const u=w[0]*re[b]-w[1]*im[b],v=w[0]*im[b]+w[1]*re[b];
     re[b]=re[a]-u;im[b]=im[a]-v;re[a]+=u;im[a]+=v;
   }
 }
 function detectors(x){
   const exact=lags.find(p=>{for(let j=128-p;j<128;j++)if(x[j]!==x[j-p])return false;return true;})||0;
   const freq=new Float64Array(N),power=new Float64Array(65);
   for(const a of x)freq[a]+=1/128;
   let chance=0;
   for(let f=0;f<N;f++){
     chance+=freq[f]**2;if(!freq[f])continue;
     const re=new Float64Array(128),im=new Float64Array(128);
     for(let j=0;j<128;j++)re[j]=+(x[j]===f)-freq[f];
     fft(re,im);
     for(let j=1;j<=64;j++)power[j]+=re[j]**2+im[j]**2;
   }
   const energy=2*sum(power)-power[64];
   if(Math.abs(energy-128*128*(1-chance))>1e-5)throw Error("FFT energy");
   const ranks=lags.map(p=>{
     let e=0,hits=0;
     for(let k=1;k<=p/2;k++){
       const bin=Math.round(128*k/p);
       e+=power[bin]*(bin===64?1:2);
     }
     for(let j=p;j<128;j++)hits+=+(x[j]===x[j-p]);
     return {p,s:energy?e/energy-(p-1)/127:0,
       r:chance<1?(hits/(128-p)-chance)/(1-chance):0};
   }).sort((a,b)=>b.s-a.s||a.p-b.p);
   const ac=a=>a.reduce((b,v)=>v.r>b.r+.000001||Math.abs(v.r-b.r)<.000001&&v.p<b.p?v:b,{r:.4,p:0}).p;
   return {H:exact,I:ranks[0].s>.24?ranks[0].p:0,J:ac(ranks),K:ac(ranks.slice(0,4))};
 }
 function prepare(kind,seed){
   const {events,x}=trace(seed,kind);
   const blocks=profile(events,2),hints=Array.from({length:32},(_,n)=>detectors(x.slice(128*n,128*n+128)));
   function score(p,j){
     const i=p+7,b=blocks[j];if(b.cost[i]!==undefined)return;
     const a=[];
     for(let t=j*64;t<j*64+64;t++){
       const hit=x[t-p]===x[t],read=!events[t][4].includes(x[t-p]);
       a.push(1+8*(events[t][0]-+(read&&hit))+2*read);
     }
     const base=b.cost[0];b.cost[i]=sum(a);
     b.ok[i]=sum(a)<base&&quant(a,.5)<=.95*b.slowBase&&quant(a,.95)<=b.tailBase;
     b.slow[i]=[quant(a.slice(4,34),.5),quant(a.slice(34),.5)];
   }
   blocks.forEach((b,i)=>{
     const demand=events.slice(i*64,i*64+64).map(v=>1+8*v[0]);
     b.slowBase=quant(demand,.5);b.tailBase=quant(demand,.95);
   });
   return {blocks,hints,score};
 }

 const modes="DGHIJKLM".split("");
 function evaluate(data,mode,fee){
   const {blocks,hints,score}=data;
   let active=0,base=0,time=0,probes=0,changes=0,ref=0,prev="",alarm=false;
   let deadline=4,gap=4,credit=0,spent=0,detCost=0,accepted=0,bad=0,lastHint=0,first=0;
   const prices={H:.4,I:6,J:1.5,K:6.4};
   const n={H:0,I:0,J:0,K:0},reward={H:0,I:0,J:0,K:0};
   for(let step=0;step<32;step++){
     let hint=0,det=mode;
     const periodic=(mode==="G"||mode==="L"||mode==="M")&&!active&&step>=deadline;
     if(step>0&&mode!=="D"&&mode!=="G"&&(!active||alarm)){
       if(mode==="L")det="K";
       if(mode==="M"){
         if(alarm||periodic)det="J";
         else if(step%4===1||active)det="H";
         else {
           const value=m=>(reward[m]+8)/(n[m]+1)-prices[m]*fee;
           det=["H","J","I","K"].reduce((a,b)=>value(b)>value(a)?b:a,"H");
           if(value(det)<0)det=null;
         }
       }
       if(det&&credit>=prices[det]*fee){
         const c=prices[det]*fee;time+=c;credit-=c;detCost+=c;spent+=c;n[det]++;
         hint=hints[step-1][det];
         if(hint===lastHint&&!alarm&&!periodic)hint=0;
         else lastHint=hint;
       }
     }
     const probe=step===0||((alarm||periodic||hint>0)&&credit>=19.2-1e-8);
     let reset=false,pick=0,success=false;
     if(probe){probes++;if(step){credit-=19.2;spent+=19.2;}}
     const startCost=time;
     for(let j=0;j<2;j++){
       const index=step*2+j,b=blocks[index],prior=active;
       if(active>7)score(active-7,index);
       if(hint&&probe)score(hint,index);
       base+=b.cost[0];credit+=.03*b.cost[0];
       time+=b.cost[active]+64*(.02+(probe?.15:0)+(active?.04:0));
       if(ref&&b.slow[active].every(x=>x>=1.1*ref))reset=true;
       if(active&&!b.ok[active]){active=0;reset=true;}
       if(probe&&!j){
         pick=b.choice;
         if(hint&&b.ok[hint+7]&&b.cost[hint+7]<b.cost[pick])pick=hint+7;
       }
       if(probe&&j&&pick&&b.ok[pick]&&b.cost[pick]+8<b.cost[active]){
         active=pick;success=true;
         if(active>7){accepted++;if(!first)first=(step+1)*128;}
       }
       if(active!==prior){changes++;time+=8;ref=0;}
       else if(!ref)ref=b.slow[active][0];
     }
     if(probe&&step){
       if(hint){
         if(!success||active<=7)bad++;
         reward[det]+=success&&active>7?Math.max(0,blocks[step*2+1].cost[0]-blocks[step*2+1].cost[active]-8):-19.2;
       }
       gap=success?4:Math.min(8,gap*2);deadline=step+gap;
     }
     const tag=blocks[step*2+1].tag;
     if(prev&&tag!==prev)reset=true;
     if(reset)ref=0;
     alarm=reset;prev=tag;
     if(spent>.03*base+1e-6||time<startCost)throw Error("budget");
   }
   return [round(time),probes,changes,round(detCost),accepted,bad,first,...Object.values(n)];
 }
 function compare(blocks,mode,seed){
   let state=(seed^0xab31d)>>>0;
   const rng=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)+.5)/4294967296;
   const gamma=n=>{let x=0;while(n-->0)x-=Math.log(rng());return x;};
   let active=0,base=0,time=0,probes=0,changes=0,ref=0,prev="",alarm=false;
   let deadline=4,gap=4,half=0,first=-1,firstAfter=-1,credit=0,spent=0;
   const bandits={};
   for(let k=0;k<blocks.length;k+=2){
     const step=k/2,rat=mode==="B"?.01:.03;
     const a=bandits[prev]??={win:0,tries:0,seen:0};
     let probe=step===0;
     if(step>0 && credit>=19.2-1e-9){
       if(mode==="B"||mode==="C")probe=true;
       if(mode==="D")probe=alarm;
       if(mode==="E")probe=!a.tries||a.win/a.tries+Math.sqrt(2*Math.log(1+a.seen)/a.tries)>.2;
       if(mode==="F"){
         const p=gamma(1+a.win),q=gamma(1+a.tries-a.win);
         probe=p/(p+q)>.2;
       }
       if(mode==="G")probe=alarm||(!active&&step>=deadline);
     }
     
     let reset=false,pick=0,success=false;
     if(probe){
       probes++;
       if(step){credit-=19.2;spent+=19.2;}
     }
     a.seen++;
     for(let j=0;j<2;j++){
       const b=blocks[k+j],prior=active;
       base+=b.cost[0];credit+=rat*b.cost[0];
       time+=b.cost[active]+64*(.02+(probe?.15:0)+(active?.04:0));
       if(ref&&b.slow[active].every(x=>x>=1.1*ref))reset=true;
       if(active&&!b.ok[active]){active=0;reset=true;}
       if(probe&&!j)pick=b.choice;
       if(probe&&j&&pick&&b.ok[pick]&&b.cost[pick]+8<b.cost[active]){
         active=pick;success=true;
       }
       if(active!==prior){changes++;time+=8;ref=0;}
       else if(!ref)ref=b.slow[active][0];
     }
     if(probe&&step){
       a.tries++;a.win+=+success;
       gap=success?4:Math.min(8,gap*2);deadline=step+gap;
     }
     const tag=blocks[k+1].tag;
     if(prev&&tag!==prev)reset=true;
     if(reset)ref=0;
     alarm=reset;
     prev=tag;
     if(active&&first<0)first=(step+1)*128;
     if(active&&step>=16&&firstAfter<0)firstAfter=(step+1)*128;
     if(step===15)half=round(time);
     if(spent>rat*base+1e-6)throw Error("budget");
   }
   return [round(time),probes,changes,half,first,firstAfter,round(spent)];
 }

 const raw=[];
 for(const kind of kinds)for(let i=0;i<40;i++){
   const seed=241001+i,d=prepare(kind,seed);
   const results=[1,5].map(f=>modes.map(m=>evaluate(d,m,f)));
   for(let j=0;j<2;j++){
     const original=compare(d.blocks,modes[j],seed);
     if(original[0]!==results[0][j][0]||original[1]!==results[0][j][1])throw Error("D/G parity");
   }
   const target=periods[seed%10],diagnostic=["H","I","J","K"].map(m=>{
     const h=d.hints.map(o=>o[m]);
     return [h.filter(p=>p===target).length,h.filter(Boolean).length];
   });
   raw.push([kind,seed,sum(d.blocks.map(b=>b.cost[0])),results,diagnostic]);
 }
 return {kinds,modes,raw};
}
if(typeof module!=="undefined"&&require.main===module)console.log(JSON.stringify(experiment()));
