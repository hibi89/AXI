  // Ordering is evaluated against the original quoted clauses, independently
  // of the suggested ranking. The result is unique only after full enumeration.
  function orderRead(input){
    const L=data.sequence;
    need(typeof input==="string"&&input.length<=2400,"input");
    const text=clean(input.trim().replace(/\s*[\r\n]+\s*/g,". ")).replace(/\s+/g," ");
    need(text.length>=1&&text.length<=800,"input");
    need(!pattern(L.bad,"").test(text),"scope");
    let body=text.replace(pattern(L.label,""),""),roster=[];
    const counted=pattern(L.counted,"").exec(body);
    const bare=pattern(L.bare,"").exec(body);
    const start=counted||pattern(L.start,"").exec(body)||bare;
    if(start&&/[,·]/.test(start[1])){
      roster=(counted||bare===start?start[1]:start[1].replace(pattern(L.tail,""),"")).trim().split(/[,·]/).map(v=>v.trim());
      if(counted)need(roster.length===(L.numerals[counted[2]]||Number(counted[2])),"names");
      need(roster.length>=2&&roster.length<=8&&unique(roster).length===roster.length,"names");
      need(roster.every(v=>pattern("^"+L.atom+"$","").test(v)&&!L.reserved.includes(v)),"names");
      body=body.slice(start[0].length);
    }
    const group="("+[...roster].sort((a,b)=>b.length-a.length).join("|")+")";
    const linked=roster.length?pattern(L.linked.replaceAll(L.item,group),""):null;
    const rules=(roster.length?L.rules.concat(L.declared_rules):L.rules).map(([op,rev,p])=>[op,rev,pattern(roster.length?p.replaceAll(L.item,group):p,"")]);
    const items=[],facts=[];
    let queries=0;
    for(const original of body.split(/[.!?;,\n]+/)){
      const part=original.trim().replace(pattern(L.strip,""),"").trim();
      if(!part)continue;
      if(pattern(L.want,"").test(part)){
        need(!pattern(L.title_guard,"").test(part.split(/순서|순번|차례/)[0]),"scope");
        queries++;continue
      }
      const link=linked?.exec(part);
      if(link){
        need(link[1]!==link[2],"names");
        facts.push({op:"first",names:[link[1]],source:part},{op:"next",names:[link[1],link[2]],source:part});
        continue;
      }
      const matched=[];
      for(const [op,rev,expr] of rules){
        const m=expr.exec(part);
        if(!m)continue;
        const names=m.slice(1);
        if(rev)names.reverse();
        const item={op,names,source:part};
        if(!matched.some(v=>same(v,item)))matched.push(item);
      }
      need(matched.length===1,"scope");
      const fact=matched[0];
      need(unique(fact.names).length===fact.names.length&&!fact.names.some(v=>L.reserved.includes(v)),"names");
      facts.push(fact);
      for(const name of fact.names)if(!items.includes(name))items.push(name);
    }
    need(queries>=1&&queries<=2&&facts.length>=1&&facts.length<=18,"scope");
    const all=roster.length?roster:items;
    need(all.length>=2&&all.length<=8,"names");
    return {text,items:all,facts,declared:!!roster.length};
  }
  function languageAllows(f,order){
    const [a,b]=f.names;
    if(f.op==="first")return order[0]===a;
    if(f.op==="last")return order.at(-1)===a;
    if(f.op==="notfirst")return order[0]!==a;
    if(f.op==="notlast")return order.at(-1)!==a;
    const cut=order.indexOf(a);
    if(f.op==="before")return order.slice(cut+1).includes(b);
    if(f.op==="next")return order[cut+1]===b;
    const adjacent=order.slice(Math.max(0,cut-1),cut+2).includes(b);
    return f.op==="adjacent"?adjacent:!adjacent;
  }
  function byPosition(f,pos){
    const [a,b]=f.names,i=pos.get(a),d=pos.get(b)-i;
    if(!b)return {first:i===0,last:i===pos.size-1,notfirst:i>0,notlast:i<pos.size-1}[f.op];
    return {before:d>0,next:d===1,adjacent:Math.abs(d)===1,apart:Math.abs(d)>1}[f.op];
  }
  function permutations(items,prefix,out){
    if(!items.length){out.push(prefix);return}
    for(let i=0;i<items.length;i++){
      permutations([...items.slice(0,i),...items.slice(i+1)],[...prefix,items[i]],out);
    }
  }
  function nextComparison(orders,names){
    if(orders.length<2)return null;
    const pairs=[];
    for(const [i,a] of names.entries())for(const b of names.slice(i+1))pairs.push([a,b,0]);
    for(const order of orders){
      const pos=new Map(order.map((x,i)=>[x,i]));
      for(const pair of pairs)if(pos.get(pair[0])<pos.get(pair[1]))pair[2]++;
    }
    const n=orders.length;
    const [a,b,k]=pairs.reduce((a,b)=>Math.abs(2*a[2]-n)<=Math.abs(2*b[2]-n)?a:b);
    need(k>0&&k<n,"unverified");
    return [[a,b,k],[b,a,n-k]].map(([first,second,remaining])=>{
      const matches=orders.filter(p=>p.indexOf(first)<p.indexOf(second));
      need(matches.length===remaining,"unverified");
      return {first,second,remaining,example:matches[0]};
    });
  }
  function orderAudit(data,raw,obligation=languageAllows,equation=byPosition,divide=nextComparison){
    const names=data.items,facts=data.facts,pool=[];
    const valid=obj(raw)&&same(keys(raw),["order"])&&Array.isArray(raw.order)&&
      raw.order.length===names.length&&raw.order.every(x=>typeof x==="string")&&same([...raw.order].sort(),[...names].sort());
    const proposal=valid?raw.order:null;
    let decision=raw==null?"absent":valid?"received":"invalid";
    permutations(names,[],pool);
    if(proposal){
      const i=pool.findIndex(v=>v.every((x,j)=>x===proposal[j]));
      pool.unshift(...pool.splice(i,1));
    }
    let keep=pool;
    const used=[],steps=[];
    const positions=v=>new Map(v.map((x,i)=>[x,i]));
    for(let step=0;step<=facts.length;step++){
      let bad=-1,trial=null;
      for(const candidate of keep){
        bad=facts.findIndex(f=>!obligation(f,candidate));
        if(bad>=0){trial=candidate;break}
      }
      if(!trial)break;
      need(!used.includes(bad),"unverified");
      used.push(bad);
      keep=keep.filter(v=>equation(facts[bad],positions(v)));
      steps.push({order:trial,clause:bad+1,left:keep.length});
    }
    const check=pool.filter(order=>{
      const pos=positions(order);let ok=true;
      for(const f of facts){
        const pass=obligation(f,order);
        need(pass===equation(f,pos),"unverified");
        ok=ok&&pass;
      }
      return ok;
    });
    const expected=names.reduce((x,_,i)=>x*(i+1),1);
    need(check.length===keep.length&&check.every((v,i)=>v===keep[i])&&pool.length===expected,"unverified");
    let conflict=[];
    if(!keep.length){
      conflict=[...used];
      for(const i of used){
        const other=conflict.filter(j=>j!==i);
        if(!pool.some(order=>other.every(j=>obligation(facts[j],order))))conflict=other;
      }
      conflict=conflict.map(i=>i+1);
    }
    if(proposal)decision=!keep.includes(pool[0])?"refuted":keep.length===1?"consistent":"not_unique";
    const ask=divide(keep,names),examples=ask?ask.map(r=>r.example):keep.slice(0,2);
    return {proposal,decision,checks:pool.length,remaining:keep.length,examples,conflict,steps,ask};
  }
  function orderResult(text,draft=null){
    const failure=reason=>({status:"HOLD",kind:"order",reason,message:data.sequence.reasons[reason]||data.sequence.reasons.scope});
    try{
      const read=orderRead(text),audit=orderAudit(read,draft);
      const info={kind:"order",question:read.text,declared:read.declared,items:read.items,facts:read.facts,model:"off",audit};
      if(audit.remaining!==1)return {...failure(audit.remaining?"multiple":"impossible"),...info};
      return {status:"SOLVED",value:audit.examples[0],...info};
    }catch(e){
      if(!(e instanceof Hold))throw e;
      return failure(e.message);
    }
  }
