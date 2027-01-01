/* Offline AX ZERO. Language tables are compiled from the Python adapter. */
"use strict";
function createZero(lang) {
  const countOps=countRules(lang.rules);
  const {number:N, unit:U, label:L, words, reasons}=lang;
  const match=(text,pat)=>text.match(new RegExp("^(?:"+pat+")$","u"));
  const need=(ok,code="requirement_syntax")=>{if(!ok) throw new Error(code)};
  const trim=x=>x.replace(/^[ .;,:]+|[ .;,:]+$/gu,"");
  const one=m=>m>0 && (m&(m-1))===0;
  const qty=s=>/^[0-9]+$/.test(s)?Number(s):words[s];
  const seq=n=>Array.from({length:n},(_,i)=>i);
  const sum=xs=>xs.reduce((a,b)=>a+b,0);
  const bit=i=>1<<i;
  function terms(s) {
    const list=s.split(new RegExp(lang.join,"u"));
    need(list.length<=24&&list.every(x=>x),"separator");
    return list;
  }
  function extract(q) {
    need(typeof q==="string"&&q.length>0&&q.length<=1600,"length");
    let t=q.normalize("NFKC").toLowerCase().trim();
    t=t.replace(/\bsingle-elimination\b/gu,"single elimination");
    need(!/[^가-힣a-z0-9_.,:;/?!=+|\s()·]/u.test(t),"characters");
    t=t.replace(/(?<![0-9,])[0-9]{1,3}(?:,[0-9]{3})+(?![0-9,])/gu,s=>s.replace(/,/g,""))
       .replace(/[\r\n]+/g,"; ").replace(/\s+/g," ");
    need(!/\d\.\d|[0-9]{14}|!.*[가-힣a-z0-9]/u.test(t),"quantity");
    t=t.replace(/^[ .;?!]+|[ .;?!]+$/gu,"");
    const numeric=countOps.read(t);
    if(numeric)return numeric;
    const split=t.match(new RegExp(lang.prefix,"u"));
    need(split,"missing_per_unit");
    let stock=trim(t.slice(0,split.index)).replace(/\sif$/u,"").trim();
    let b=t.slice(split.index+split[0].length).trim();
    const question=new RegExp(lang.question,"u");
    const middle=stock.match(question),tail=b.match(question);
    if(middle)stock=trim(stock.slice(0,middle.index));
    if(tail)b=trim(b.slice(0,tail.index));
    else need(middle||/(?:재고|stock|보유|inventory)\s*[:=]/u.test(stock)||/(?:세트당|묶음당|한 세트에|per kit|each kit)/u.test(split[0]),"missing_question");
    stock=trim(stock.replace(new RegExp(lang.stockStart,"u"),"").replace(new RegExp(lang.stockEnd,"u"),""));
    b=trim(b.replace(new RegExp(lang.bodyEnd,"u"),"").replace(/(?<=개)[를을이가]$/u,""));
    need(stock&&b,"missing_stock");
    const names=[],x=[],units=[],aliases=new Map();
    for (const part of terms(stock)) {
      let m=match(part,"("+L+"?)\\s*(?:[=:]\\s*|\\s+)("+N+")\\s*("+U+")?")||
            match(part,"([가-힣]+?)\\s*([0-9]+)\\s*("+U+")");
      let label,raw,u;
      if (m) {
        [,label,raw,u]=m;
        if(u&&label.length>1&&/[이가은는]$/u.test(label)){
          const stem=label.slice(0,-1);
          const noun=new RegExp("(?<![가-힣a-z0-9_])"+stem+"(?=\\s|[0-9/+,:]|$)","u");
          if(/(구슬이|재료가|블록이)$/u.test(label)||(noun.test(b)&&!b.includes(label)))label=stem;
        }
      } else {
        m=match(part,"("+N+")\\s+("+L+")");
        need(m,"stock_syntax");
        [,raw,label]=m;
      }
      need(label.length<=48&&!names.includes(label)&&!new RegExp(lang.badLabel,"u").test(label),"stock_label");
      need(qty(raw)<=1e12,"quantity");
      names.push(label);
      x.push(qty(raw));
      units.push(u||null);
    }
    const n=names.length, full=bit(n)-1;
    need(n>0&&n<=8,"materials");
    names.forEach((s,i)=>{
      const sub=new Set([s]);
      if(/^[a-z0-9_ ]+$/.test(s)){
        if(s.endsWith("s")&&!s.endsWith("ss")){
          sub.add(s.slice(0,-1));
          if(/(xes|ches|shes)$/.test(s))sub.add(s.slice(0,-2));
          if(s.endsWith("ies"))sub.add(s.slice(0,-3)+"y");
        }
        if(s.includes(" "))sub.add(s.split(" ")[0]);
      } else if(/ (구슬|블록|공|종이|카드|천)$/u.test(s))sub.add(s.split(" ")[0]);
      for(const a of sub)aliases.set(a,(aliases.get(a)||0)|bit(i));
    });
    names.forEach((s,i)=>aliases.set(s,bit(i)));
    function resolve(label,u) {
      const mask=aliases.get(label);
      need(one(mask),"unknown_material");
      const real=units[Math.log2(mask)];
      need(!u||!real||u===real,"unit_mismatch");
      return mask;
    }
    function sameUnits(mask){
      need(new Set(units.filter((v,i)=>mask&bit(i))).size<=1,"unit_required");
    }
    function term(p){
      p=p.replace(/^(?:추가로 |추가 |더 |또 |plus )/u,"").replace(/(?<=개)(?:를|을)?\s*더$/u,"");
      let m=match(p,lang.pair);
      if(m){
        const a=resolve(m[1],m[4]),d=resolve(aliases.has(m[2])?m[2]:m[2].replace(/(?:을|를)$/u,""),m[4]);
        need(a!==d,"repeated_requirement");
        return [[a,qty(m[3])],[d,qty(m[3])]];
      }
      m=match(p,lang.eachKo)||match(p,lang.eachEn);
      if(m)return names.map(name=>[resolve(name,m[2]),qty(m[1])]);
      m=match(p,lang.anyKo);
      if(m){
        need((!p.includes("둘 중")||n===2)&&(!/(셋 중|세 가지)/u.test(p)||n===3),"ambiguous_choice");
        sameUnits(full);
        for(const name of names)resolve(name,m[2]);
        return [[full,qty(m[1])]];
      }
      m=match(p,lang.anyEn);
      if(m){
        sameUnits(full);
        need(m[2]!=="either"||n===2,"ambiguous_choice");
        return [[full,m[1]==="a third"?1:qty(m[1])]];
      }
      let count,label,u;
      m=match(p,lang.leading);
      if(m&&!/[가-힣]/u.test(p)){
        count=qty(m[1]);label=m[2];
      } else {
        m=match(p,lang.trailing);
        need(m);
        label=m[1].trim();count=qty(m[2]);u=m[3];
      }
      const parts=label.replace(/ 중$/u,"").trim().replace(/^[()]+|[()]+$/gu,"").split(new RegExp(lang.group,"u"));
      let mask=0;
      for (const s of parts){
        const a=resolve(s.trim(),u);
        need(!(mask&a),"repeated_choice");
        mask|=a;
      }
      need(parts.length===1||count===1||label.includes("/")||p.includes("from ")||p.includes(" 중"),"ambiguous_choice");
      sameUnits(mask);
      return [[mask,count]];
    }
    function slots(s){
      const totals=new Map();
      for (const p of terms(s)){
        if(p.startsWith("a third "))need(sum([...totals.values()])===2,"ordinal_mismatch");
        for (const [mask,c] of term(p)){
          need(!totals.has(mask),"repeated_requirement");
          need(Number.isInteger(c)&&c>=1&&c<=1e6,"invalid_slot");
          totals.set(mask,c);
        }
      }
      need(totals.size<=24,"too_many_requirements");
      return [...totals.entries()].sort((a,b)=>a[0]-b[0]);
    }
    const opts=b.replace(/(?<=씩)\s*쓰고\s+/gu,", ").split(new RegExp(lang.alternatives,"u"));
    for(const opt of opts){
      let depth=0;
      for(const c of opt){
        depth+=(c==="(")-(c===")");
        need(depth>=0&&depth<=1,"parentheses");
      }
      need(!depth,"parentheses");
    }
    if(opts.length===1)return {names,x,units,slots:slots(opts[0])};
    need(opts.length===2,"two_alternatives_only");
    const recipes=opts.map(p=>{
      const row=Array(n).fill(0);
      for (const [mask,c] of slots(p.replace(/^[() ]+|[() ]+$/gu,""))){
        need(one(mask),"mixed_alternatives");
        row[Math.log2(mask)]=c;
      }
      return row;
    });
    return {names,x,units,recipes};
  }

  // Edmonds-Karp feasibility check using integral augmenting paths. No network access.
  function flow(plan,k){
    const {x,slots}=plan,n=x.length,m=slots.length,s=n+m,t=s+1;
    const c=seq(t+1).map(()=>Array(t+1).fill(0));
    x.forEach((v,i)=>c[s][i]=v);
    let total=0;
    for(const [j,[mask,q]] of slots.entries()){
      c[n+j][t]=q*k;
      total+=q*k;
      for(const i of seq(n))if(mask&bit(i))c[i][n+j]=q*k;
    }
    while(total>0){
      const prev=Array(t+1).fill(-1),queue=[s];
      prev[s]=s;
      for (let p=0;p<queue.length&&prev[t]<0;p++){
        const i=queue[p];
        for(let j=0;j<=t;j++)if(c[i][j]>0&&prev[j]<0){prev[j]=i;queue.push(j);}
      }
      need(prev[t]>=0,"verification");
      let step=total;
      for(let j=t;j!==s;j=prev[j])step=Math.min(step,c[prev[j]][j]);
      for(let j=t;j!==s;j=prev[j]){c[prev[j]][j]-=step;c[j][prev[j]]+=step;}
      total-=step;
    }
    return seq(m).map(j=>c[n+j].slice(0,n));
  }

  // Use BigInt for large infeasible intermediate products.
  function interval({recipes:[a,b],x},k){
    let lo=0,hi=k;
    for(let i=0;i<x.length;i++){
      if(a[i]===b[i]){
        if(BigInt(k)*BigInt(a[i])>BigInt(x[i]))return [k+1,k];
        continue;
      }
      const cheap=Math.min(a[i],b[i]),extra=Math.abs(a[i]-b[i]);
      const remaining=BigInt(x[i])-BigInt(cheap)*BigInt(k);
      if(remaining<0n)return [k+1,k];
      const permitted=Number(remaining/BigInt(extra));
      if(a[i]>b[i])hi=Math.min(hi,permitted);
      else lo=Math.max(lo,k-permitted);
    }
    return [lo,hi];
  }

  function solve(plan) {
    if(plan.op)return countOps.solve(plan);
    const {names,x,slots,recipes}=plan,n=x.length;
    let value,proof,allocation;
    if(slots){
      let smallest=Infinity;
      const cuts=[];
      for(let s=1;s<bit(n);s++){
        const forced=slots.filter(([mask])=>!(mask&~s));
        const per=sum(forced.map(row=>row[1]));
        if(!per)continue;
        const ids=seq(n).filter(i=>s&bit(i));
        const have=sum(ids.map(i=>x[i]));
        const k=Math.floor(have/per);
        if(k<smallest){smallest=k;proof={ids,have,per,required:(k+1)*per};}
        let connected=bit(ids[0]),before;
        do {
          before=connected;
          for(const [mask] of forced)if(mask&connected)connected|=mask;
        } while(before!==connected);
        if(connected===s)cuts.push({ids,per});
      }
      value=smallest;
      proof.cuts=cuts;
      allocation=flow(plan,value);
    } else {
      let lo=0,hi=sum(x)+1;
      while(lo+1<hi){
        const k=Math.floor((lo+hi)/2),[l,h]=interval(plan,k);
        if(l<=h)lo=k;
        else hi=k;
      }
      value=lo;
      const [first]=interval(plan,lo),counts=[first,value-first];
      allocation=recipes.map((row,j)=>row.map(cost=>cost*counts[j]));
      const [min,max]=interval(plan,hi);
      proof={counts,min,max};
    }
    const left=x.map((v,i)=>v-sum(allocation.map(row=>row[i])));
    const result={value,proof,allocation,left};
    need(verify(plan,result),"verification");
    return result;
  }

  function verify(plan,result){
    if(plan.op)return countOps.check(plan,result);
    const {slots,x,recipes}=plan,{value:k,allocation,proof,left}=result;
    if(!Number.isSafeInteger(k)||k<0||k>sum(x)||!allocation||allocation.length!==(slots||recipes).length)return false;
    if(allocation.some(row=>row.length!==x.length||row.some(z=>!Number.isSafeInteger(z)||z<0)))return false;
    if(x.some((v,i)=>!Number.isSafeInteger(left[i])||left[i]<0||left[i]+sum(allocation.map(row=>row[i]))!==v))return false;
    if(slots){
      if(!slots.every(([mask,qty],j)=>sum(allocation[j])===qty*k&&allocation[j].every((z,i)=>!z||(mask&bit(i)))))return false;
      const ids=new Set(proof.ids);
      if(!ids.size||ids.size!==proof.ids.length||proof.ids.some(i=>!Number.isInteger(i)||i<0||i>=x.length))return false;
      let compulsory=0;
      for(const [mask,qty] of slots){
        if(x.every((_,i)=>!(mask&bit(i))||ids.has(i)))compulsory+=qty;
      }
      return compulsory===proof.per&&sum(proof.ids.map(i=>x[i]))===proof.have&&proof.required===compulsory*(k+1)&&proof.required>proof.have;
    }
    const counts=proof.counts;
    if(counts.length!==2||counts.some(z=>!Number.isSafeInteger(z)||z<0)||sum(counts)!==k)return false;
    if(!recipes.every((row,j)=>row.every((cost,i)=>allocation[j][i]===counts[j]*cost)))return false;
    // Each component trims the interval by monotonic feasibility, using bisection.
    let min=0,max=k+1;
    for(const i of seq(x.length)){
      const a=recipes[0][i],b=recipes[1][i],cheap=Math.min(a,b),expensive=Math.max(a,b);
      if(BigInt(k+1)*BigInt(cheap)>BigInt(x[i])){min=k+2;max=k+1;break;}
      if(cheap===expensive)continue;
      let l=0,r=k+2;
      while(l+1<r){
        const h=Math.floor((l+r)/2);
        if(BigInt(h)*BigInt(expensive)+BigInt(k+1-h)*BigInt(cheap)<=BigInt(x[i]))l=h;else r=h;
      }
      if(a>b)max=Math.min(max,l);else min=Math.max(min,k+1-l);
    }
    return min>max&&proof.min===min&&proof.max===max;
  }
  function answer(input){
    try {
      const plan=extract(input);
      return {status:"SOLVED",plan,...solve(plan)};
    } catch(err){
      const message=reasons[err.message]||"조건을 모두 읽지 못했어요. 예시처럼 재고와 한 세트의 필요량을 적어 주세요.";
      return {status:"HOLD",reason:err.message,message};
    }
  }
  return {answer,extract,solve,verify,counts:countOps};
}
