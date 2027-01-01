"use strict";
// AX ZERO Z005. Costs are synthetic; nothing is read from a device.
function experiment() {
 const P=24,N=16,W=192,T=4096,trials=40;
 const kinds=["exact","jitter","smooth","transition","switch","random"];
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
    const stream=[];
    let last=pick(N);
    for(let t=0;t<length;t++){
      let v;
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
     }),+(t>=24&&x[t]===x[t-24]),+(t>=17&&x[t]===x[t-17])]);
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
 function run(blocks,mode,scale,g,decision){
   let active=0,wait=0,gap=0,base=0,served=0,extra=0,learning=0,tests=0,swaps=0,signals=0,stops=0;
   let ref=0,prev="",stable=0,paused=false;
   const curve=[];
   const v2=mode!=="z002";
   for(let k=0;k<blocks.length;k+=2){
     const tag=blocks[k+1].tag;
     let explore=!wait&&!paused;
     if(v2&&k>0){
       const H=Math.min(512,stable*128,Math.max(0,T-k*64-128));
       const G=active||mode==="cold"?0:g[prev]||0;
       const C=(128*(.15+decision)+16)*scale;
       if(explore&&H*G<=C)explore=false;
     }
     let reset=false,pick=0;
     if(explore)tests++;
     for(let j=0;j<2;j++){
       const b=blocks[k+j],prior=active;
       base+=b.cost[0];served+=b.cost[active];
       const fee=64*scale*(.01+(v2?decision:0)+(explore?.15:0));
       learning+=fee;extra+=fee+64*scale*(active?.04:0);
       if(v2&&ref&&b.slow[active].every(x=>x>=1.1*ref))reset=true;
       if(active&&!b.ok[active]){active=0;reset=true;}
       if(explore&&!j)pick=b.choice;
       if(explore&&j&&pick&&b.ok[pick]&&b.cost[pick]+scale*8<b.cost[active])active=pick;
       if(active!==prior){swaps++;extra+=scale*8;ref=0;}
       else if(!ref)ref=b.slow[active][0];
     }
     if(!v2){
       if(explore){gap=active?0:Math.min(8,gap*2+1);wait=gap;}
       else wait--;
     }else{
       if(prev&&tag!==prev)reset=true;
       stable=tag===prev?stable+1:1;
       if(reset){signals++;paused=false;gap=wait=0;ref=0;}
       else if(wait)wait--;
       else if(!paused){
         if(gap===8&&!explore){paused=true;stops++;}
         else{gap=Math.min(8,gap*2+1);wait=gap;}
       }
     }
     prev=tag;
     if(checkpoints.includes((k+2)*64))curve.push([round(base),round(served+extra),round(learning),tests,swaps,signals,stops]);
   }
   return curve;
 }

 // Each experiment compares the same six candidates. Arms: probe or skip.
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
 const modes="ABCDEFG".split(""),raw=[];
 const all=[...kinds,"late","shifted","late16"];
 for(const kind of all)for(let i=0;i<trials;i++){
   const seed=(["shifted","late16"].includes(kind)?149001:103001)+i;
   const events=trace(seed,kind),b=profile(events,2);
   const z=run(b,"z002",1,{},.01),a=run(b,"cold",1,{},.01);
   const f=a.at(-1);
   const results=[[f[1],f[3],f[4],a.at(-2)[1],null,null,round((f[3]-1)*19.2)],
     ...modes.slice(1).map(m=>compare(b,m,seed))];
   raw.push([kind,seed,z.at(-1)[1],f[0],results]);
 }
 return {modes,all,raw};
}
if(typeof module!=="undefined"&&require.main===module)console.log(JSON.stringify(experiment()));
