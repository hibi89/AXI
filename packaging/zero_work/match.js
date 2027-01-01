  // Work with two disjoint inventories. Candidate names come only from the input.
  function isMatch(text,source){
    if(source!=null&&!(typeof source==="string"&&!source.trim()))return false;
    const m=data.matching;
    return typeof text==="string"&&/[,·]/.test(text)&&pattern(m.unique,"").test(text)&&pattern(m.aim,"").test(text);
  }
  function matchRead(input){
    const m=data.matching;
    need(typeof input==="string"&&input.length<=2400,"input");
    const text=clean(input.trim().replace(/\s*[\r\n]+\s*/g,". ")).replace(/\s+/g," ");
    need(text.length>0&&text.length<=800,"input");
    need(!pattern(m.bad,"").test(text),"scope");
    const rosters=[],roles=[];
    let body=text.replace(pattern(m.label,""),"");
    for(let i=0;i<2;i++){
      const start=pattern(m.inventory,"").exec(body);
      need(start,"roster");
      const names=start[2].split(/[,·]/).map(v=>v.trim());
      if(/(?:입니다|이야|예요|야)$/.test(names.at(-1)))need(body.slice(start[0].length).includes(names.at(-1)),"roster");
      if(start[3])need(names.length===(data.sequence.numerals[start[3]]||Number(start[3])),"roster");
      need(names.length>=2&&names.length<=8&&unique(names).length===names.length,"roster");
      need(names.every(v=>!["__proto__","constructor","prototype","tostring","valueof","hasownproperty"].includes(v.toLowerCase())),"roster");
      roles.push(start[1]);rosters.push(names);body=body.slice(start[0].length);
    }
    const [slots,items]=rosters;
    need(slots.length===items.length&&slots.every(x=>!items.includes(x))&&roles[0]!==roles[1],"roster");
    const exact="("+slots.concat(items).sort((x,y)=>y.length-x.length).join("|")+")";
    const rules=m.rules.map(([op,line])=>[op,pattern("^"+line.replaceAll("@",exact)+"$","")]);
    let goals=0,asks=0;
    const facts=[];
    for(const original of body.split(/[.!?;,]+/)){
      const part=original.trim().replace(pattern(m.skip,""),"");
      if(!part)continue;
      const explicit=pattern(m.each,"").exec(part)||pattern(m.different,"").exec(part);
      if(explicit){
        need(explicit.slice(1).every(v=>v===roles[1]),"relation");
        goals++;continue
      }
      if(pattern(m.want,"").test(part)){goals++;continue}
      if(pattern(m.ask,"").test(part)){asks++;continue}
      const found=[];
      for(const [op,rx] of rules){
        const hit=rx.exec(part);
        if(hit){
          const entry=[op,...hit.slice(1)];
          if(!found.some(t=>same(t,entry)))found.push(entry);
        }
      }
      need(found.length===1,"scope");
      const [op,subject,...choices]=found[0],reverse=items.includes(subject);
      need(unique(choices).length===choices.length&&choices.every(k=>(reverse?slots:items).includes(k)),"relation");
      facts.push({op,subject,choices,reverse,source:part});
    }
    need(goals===1&&asks<=1&&facts.length>=1&&facts.length<=18,"scope");
    return {text,roles,slots,items,facts};
  }
  function matchGraph({slots,items,facts}){
    const edges=slots.map(x=>items.filter(y=>facts.every(f=>{
      const [s,t]=f.reverse?[y,x]:[x,y];
      if(f.op==="yes"&&f.choices.length===1&&f.choices[0]===t&&s!==f.subject)return false;
      return s!==f.subject||f.choices.includes(t)===(f.op==="yes");
    })));
    const cache=new Map();
    function count(i,available){
      if(i===slots.length)return Number(available===0);
      if(cache.has(available))return cache.get(available);
      let n=0;
      for(const [j,x] of items.entries()){
        if((available&(1<<j))&&edges[i].includes(x))n+=count(i+1,available^(1<<j));
      }
      cache.set(available,n);
      return n;
    }
    const size=count(0,(1<<items.length)-1);
    let deficit=null;
    if(size===0){
      function find(indices,start,k){
        if(deficit)return;
        if(indices.length===k){
          const choices=items.filter(v=>indices.some(i=>edges[i].includes(v)));
          if(choices.length<k)deficit={slots:indices.map(i=>slots[i]),choices};
          return;
        }
        for(let i=start;i<slots.length;i++)find([...indices,i],i+1,k);
      }
      for(let k=1;k<=slots.length&&!deficit;k++)find([],0,k);
      need(deficit,"unverified");
    }
    return {edges,size,deficit};
  }
  function matchProposal(s){
    need(typeof s==="string"&&s.length<=800,"candidate");
    const input=s.replaceAll("→","=").replaceAll("\n",",");
    const pairs=Object.create(null);
    for(const line of input.split(",")){
      const pair=line.split("=").map(x=>x.trim());
      need(pair.length===2&&pair.every(Boolean)&&!own(pairs,pair[0]),"candidate");
      pairs[pair[0]]=pair[1];
    }
    return {pairs};
  }
  function matchAudit(read,draft){
    const {slots,items}=read;
    const valid=obj(draft)&&same(keys(draft),["pairs"])&&obj(draft.pairs)&&same(keys(draft.pairs).sort(),[...slots].sort());
    const raw=draft==null?null:valid?{order:slots.map(k=>draft.pairs[k])}:{};
    const obligation=(f,p)=>{
      const value=f.reverse?slots[p.indexOf(f.subject)]:p[slots.indexOf(f.subject)];
      return f.choices.includes(value)===(f.op==="yes");
    };
    const equation=(f,pos)=>{
      const any=f.reverse?f.choices.some(k=>pos.get(f.subject)===slots.indexOf(k)):
                    f.choices.some(k=>pos.get(k)===slots.indexOf(f.subject));
      return f.op==="yes"?any:!any;
    };
    const divide=(possible,names)=>{
      if(possible.length<2)return null;
      let best=null;
      for(const [i,slot] of slots.entries())for(const item of names){
        let n=0;
        for(const p of possible)if(p[i]===item)n++;
        const gap=Math.abs(2*n-possible.length);
        if(n&&n<possible.length&&(!best||gap<best.gap))best={gap,i,slot,item,n};
      }
      need(best,"unverified");
      const {i,slot,item,n}=best;
      return [true,false].map(accept=>({slot,item,accept,remaining:accept?n:possible.length-n,
          example:possible.find(p=>(p[i]===item)===accept)}));
    };
    const audit=orderAudit(read,raw,obligation,equation,divide);
    const graph=matchGraph(read);
    need(graph.size===audit.remaining&&audit.examples.every(p=>p.every((v,i)=>graph.edges[i].includes(v))),"unverified");
    return {...audit,graph};
  }
  function matchResult(text,draft=null){
    const reasons=data.matching.reasons;
    const fail=reason=>({kind:"match",status:"HOLD",reason,message:reasons[reason]||reasons.scope});
    try{
      const read=matchRead(text),audit=matchAudit(read,draft);
      const {slots,items,facts,roles}=read;
      const info={kind:"match",question:read.text,model:"off",audit,slots,items,facts,roles};
      if(audit.remaining!==1)return {...info,...fail(audit.remaining?"multiple":"impossible")};
      const value=Object.fromEntries(slots.map((k,i)=>[k,audit.examples[0][i]]));
      return {status:"SOLVED",value,...info};
    }catch(e){
      if(!(e instanceof Hold))throw e;
      return fail(e.message);
    }
  }
