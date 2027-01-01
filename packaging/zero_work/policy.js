  // Questions about an explicit policy in a single situation.
  function isPolicy(q,source){
    if(source!=null&&!(typeof source==="string"&&!source.trim()))return false;
    return typeof q==="string"&&q.length<=2400&&q.trimEnd().endsWith("?")&&
      !/[0-9|\t]/.test(q)&&pattern(data.policy.hint,"").test(q)&&/[.!;\n]/.test(q);
  }
  function policyRead(input){
    const g=data.policy,rx=(key,flags="")=>pattern(g[key],flags);
    need(typeof input==="string"&&input.length<=2400,"input");
    const text=clean(input.trim().replace(/[\r\n]+/g,". ")).replace(/\s+/g," ");
    need(text.length>0&&text.length<=800,"input");
    need(text.endsWith("?")&&text.indexOf("?")===text.length-1,"query");
    let body=text.slice(0,-1);
    for(let i=0;i<2;i++)body=body.replace(rx("intro"),"");
    const pieces=body.split(/[.!;]+/).map(x=>x.trim()).filter(Boolean);
    need(pieces.length>=2&&pieces.length<=17,"size");
    const atoms=[],facts=[],forms=g.forms.map(([ctx,p,tail,yes])=>[ctx,pattern(p,""),tail,yes]);
    function literal(value,mode){
      const s=value.trim();
      need(s.length>1&&s.length<=72&&rx("text").test(s),"literal");
      for(const [context,rule,tail,yes] of forms){
        if(context!==mode)continue;
        const m=rule.exec(s);
        if(!m)continue;
        const prefix=m[1].trim();
        need(prefix&&!rx("other").test(prefix+" "),"literal");
        need(!/(?:아니|않|라도|만|뿐|하더|하겠|라든지|부터|까지|라고|있지|없지|더라|오로지)$/.test(prefix),"literal");
        let term;
        if(tail.startsWith("@")){
          const consonant=Number(tail.slice(1)),syllable=prefix.charCodeAt(prefix.length-1);
          need(syllable>=44032&&syllable<=55203&&(syllable-44032)%28===consonant,"literal");
          term=prefix.slice(0,-1)+String.fromCharCode(syllable-consonant)+"다";
        }else term=prefix+(["있다","가능하다"].includes(tail)?" ":"")+tail;
        need(term.length<=64,"size");
        if(!atoms.includes(term))atoms.push(term);
        return (yes?1:-1)*(atoms.indexOf(term)+1);
      }
      throw new Hold("literal");
    }
    function cleanPart(piece){
      let s=piece;
      for(let i=0;i<2;i++)s=s.replace(rx("mark"),"").trim();
      need(s&&!rx("block").test(s),"scope");
      return s;
    }
    for(const source of pieces.slice(0,-1)){
      const s=cleanPart(source);
      const parts=[...s.matchAll(rx("hint","g"))];
      need(parts.length<=1,"scope");
      if(!parts.length){
        facts.push({source,terms:[],join:"all",head:literal(s,"fact")});
        continue;
      }
      const end=parts[0].index+parts[0][0].length;
      const left=s.slice(0,end).trimEnd().replace(/,+$/,"").trim(),right=s.slice(end).trim();
      need(left&&right,"scope");
      const units=left.split(/(거나|고)(?:,\s*|\s+)/),links=units.filter((v,i)=>i%2===1);
      need(links.length<=2&&unique(links).length<=1,"scope");
      const terms=units.slice(0,-1).filter((v,i)=>i%2===0).map(v=>literal(v,"link"));
      terms.push(literal(units.at(-1),"if"));
      need(unique(terms.map(Math.abs)).length===terms.length,"scope");
      const head=literal(right,"fact");
      need(!terms.map(Math.abs).includes(Math.abs(head)),"scope");
      facts.push({source,terms,join:links.includes("거나")?"any":"all",head});
    }
    need(facts.some(f=>f.terms.length>0),"scope");
    const query=literal(cleanPart(pieces.at(-1)),"ask");
    need(atoms.length>=2&&atoms.length<=10,"size");
    need(facts.some(f=>[f.head,...f.terms].map(Math.abs).includes(Math.abs(query))),"query");
    const linked=new Set([Math.abs(query)]);
    for(let i=0;i<atoms.length;i++){
      for(const f of facts){
        const group=[f.head,...f.terms].map(Math.abs);
        if(group.some(v=>linked.has(v)))group.forEach(v=>linked.add(v));
      }
    }
    for(const f of facts)if(!linked.has(Math.abs(f.head)))
      need(!f.terms.length&&rx("observation").test(cleanPart(f.source)),"scope");
    return {text,atoms,facts,query,ask:pieces.at(-1)+"?"};
  }
  function policyAudit({facts,atoms,query},draft){
    const worlds=Array.from({length:1<<atoms.length},(_,mask)=>atoms.map((_,i)=>(mask&(1<<i))?i+1:-(i+1)));
    const weight=w=>w.filter(v=>v>0).length;
    const candidates=worlds.map((_,i)=>i).sort((a,b)=>weight(worlds[a])-weight(worlds[b])||a-b);
    const direct=(f,m)=>{
      const w=worlds[m];
      const on=f.join==="all"?f.terms.every(v=>w.includes(v)):f.terms.some(v=>w.includes(v));
      return !on||w.includes(f.head);
    };
    const cuts=facts.map(f=>{
      const clauses=f.join==="any"?f.terms.map(t=>[-t,f.head]):[[...f.terms.map(t=>-t),f.head]];
      const legal=new Set(candidates.filter(m=>clauses.every(row=>row.some(t=>Boolean(m&(1<<(Math.abs(t)-1)))===(t>0)))));
      need(candidates.every(m=>direct(f,m)===legal.has(m)),"unverified");
      return legal;
    });
    let allowed=[...candidates];
    const steps=[];
    while(allowed.length){
      const m=allowed.find(x=>facts.some(f=>!direct(f,x)));
      if(m===undefined)break;
      const j=facts.findIndex(f=>!direct(f,m)),after=allowed.filter(x=>cuts[j].has(x));
      need(after.length<allowed.length&&!after.includes(m)&&steps.length<facts.length,"unverified");
      steps.push({world:worlds[m],clause:j+1,left:after.length});
      allowed=after;
    }
    need(same(allowed,candidates.filter(m=>facts.every(f=>direct(f,m)))),"unverified");
    const yes=allowed.filter(m=>worlds[m].includes(query)),no=allowed.filter(m=>worlds[m].includes(-query));
    need(yes.length+no.length===allowed.length,"unverified");
    const verdict=yes.length?(no.length?"UNKNOWN":"YES"):no.length?"NO":"CONFLICT";
    const examples=[yes,no].filter(xs=>xs.length).map(xs=>worlds[xs[0]]);
    let core=[],clarify=null;
    const necessary=[];
    if(verdict!=="UNKNOWN"){
      const target=verdict==="YES"?query:-query;
      const adverse=candidates.filter(m=>verdict==="CONFLICT"||!worlds[m].includes(target));
      core=facts.map((_,i)=>i);
      const missing=ids=>adverse.find(m=>ids.every(j=>cuts[j].has(m)));
      for(let j=facts.length-1;j>=0;j--){
        const trial=core.filter(v=>v!==j);
        if(missing(trial)===undefined)core=trial;
      }
      need(core.length&&missing(core)===undefined,"unverified");
      for(const j of core){
        const m=missing(core.filter(v=>v!==j));
        need(m!==undefined&&!direct(facts[j],m),"unverified");
        necessary.push({clause:j+1,world:worlds[m]});
      }
    }else{
      const options=[];
      for(let p=1;p<=atoms.length;p++){
        if(p===Math.abs(query))continue;
        const branches=[];
        for(const literal of [p,-p]){
          const group=allowed.filter(m=>worlds[m].includes(literal));
          if(!group.length)break;
          const n=group.filter(m=>worlds[m].includes(query)).length;
          branches.push({literal,yes:n,no:group.length-n});
        }
        if(branches.length!==2)continue;
        const loss=branches.reduce((a,b)=>a+(b.yes&&b.no?b.yes+b.no:0),0);
        if(loss<allowed.length)options.push([loss,Math.max(...branches.map(b=>b.yes+b.no)),p,branches]);
      }
      if(options.length)clarify=options.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2])[0][3];
    }
    const proposal=obj(draft)&&same(keys(draft),["verdict"])&&["YES","NO","UNKNOWN","CONFLICT"].includes(draft.verdict)?draft.verdict:null;
    let counterexample=null,decision;
    if(draft==null)decision="absent";
    else if(proposal===null)decision="invalid";
    else if(proposal===verdict)decision="consistent";
    else{
      const possible=proposal==="YES"?no:proposal==="NO"?yes:proposal==="CONFLICT"?allowed:[];
      if(possible.length)counterexample=worlds[possible[0]];
      decision=counterexample?"refuted":"disproved_by_exhaustion";
    }
    return {verdict,proposal,decision,counterexample,checks:worlds.length,remaining:allowed.length,
      yes:yes.length,no:no.length,examples,steps,core:core.map(i=>i+1),necessary,clarify};
  }
  function policyResult(input,draft=null){
    const fail=reason=>({kind:"policy",status:"HOLD",reason,message:data.policy.reasons[reason]||data.policy.reasons.scope});
    try{
      const reading=policyRead(input),{text,...clauses}=reading,audit=policyAudit(reading,draft);
      const out={kind:"policy",model:"off",question:text,audit,...clauses};
      if(["YES","NO"].includes(audit.verdict))return {...out,status:"SOLVED",value:audit.verdict};
      return {...out,...fail(audit.verdict==="CONFLICT"?"conflict":"undetermined")};
    }catch(e){
      if(!(e instanceof Hold))throw e;
      return fail(e.message);
    }
  }
