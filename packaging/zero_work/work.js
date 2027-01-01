/* Offline record reader. The build copies language cues from the Python reader.
   No dynamic evaluation, network or persistent state. */
function createWork(data) {
  "use strict";
  const L=data.language, limit=1000000000, terms=new Set(L.words);
  const own=(x,k)=>Object.hasOwn(x,k);
  const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  const stable=x=>Array.isArray(x)?x.map(stable):obj(x)?
    Object.fromEntries(Object.keys(x).sort().map(k=>[k,stable(x[k])])):x;
  const same=(x,y)=>JSON.stringify(stable(x))===JSON.stringify(stable(y));
  const keys=Object.keys;
  const unique=x=>Array.from(new Set(x));
  const natural=x=>Number.isSafeInteger(x)&&x>=0&&x<=limit;
  const keySrc="[A-Za-z가-힣][A-Za-z0-9_가-힣]{0,23}";
  const headRx=new RegExp("^("+keySrc+")(?:\\(("+L.unit+")\\))?$");
  const amountRx=new RegExp("^(0|[1-9][0-9]{0,9})\\s*("+L.unit+")?$");
  const qtyRx=new RegExp("(?<![0-9,])([1-9][0-9]{0,2}(?:,[0-9]{3})+|[0-9]{1,11})(?:\\s*("+L.unit+"))?","g");
  class Hold extends Error {}
  function need(ok,key) { if(!ok) throw new Hold(key); }
  function clean(t) {
    need(typeof t==="string"&&t.length<=160000,"size");
    need(!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060\ufeff\ud800-\udfff]/u.test(t),"input");
    return t.normalize("NFC").trim();
  }
  function notes(text) {
    const start=new RegExp("^("+keySrc+"?)(?:은|는)\\s+(.+)$");
    const part=new RegExp("^\\s*("+keySrc+")(?:\\s*[:=]\\s*|\\s+)([^:=,]+?)\\s*$");
    const rows=[];
    for(let line of text.replace(/[.;]+$/,"").split(/[.;\n]+\s*/)) {
      const row=Object.create(null);
      const m=start.exec(line.trim());
      if(m){ row["이름"]=m[1]; line=m[2]; }
      for(const phrase of line.split(",")){
        const t=part.exec(phrase);
        need(t&&!own(row,t[1]),"table");
        row[t[1]]=t[2];
      }
      need(!rows.length||same(keys(rows[0]).sort(),keys(row).sort()),"table");
      rows.push(row);
      need(rows.length<=512,"size");
    }
    return rows;
  }
  function table(source) {
    if(Array.isArray(source)) return source;
    const text=clean(source), lines=text.split(/\r\n?|\n/);
    need(text.length>0,"table");
    let sep=["\t",",","|"].find(c=>lines[0].includes(c));
    const named=new RegExp("^"+keySrc+"?(은|는)\\s");
    if(!sep||lines.length===1||/[:=]/.test(lines[0])||named.test(lines[0])) {
      if(!sep&&lines.length>1&&headRx.test(lines[0].trim())) sep="\t";
      else return notes(text);
    }
    const names=lines[0].split(sep).map(x=>x.trim());
    need(names.length===unique(names).length,"header");
    return lines.slice(1).map(line=>{
      const cells=line.split(sep).map(x=>x.trim());
      need(cells.length===names.length,"table");
      return Object.fromEntries(names.map((n,i)=>[n,cells[i]]));
    });
  }
  function normalize(raw) {
    need(Array.isArray(raw)&&raw.length>0&&raw.length<=512,"size");
    need(obj(raw[0])&&keys(raw[0]).length>=1&&keys(raw[0]).length<=12,"header");
    const fields=keys(raw[0]);
    need(raw.every(r=>obj(r)&&keys(r).length===fields.length&&fields.every(k=>own(r,k))),"table");
    const schema={},rows=raw.map(()=>({})),profile={};
    for(const k of fields){
      const h=headRx.exec(clean(k));
      need(h&&!["constructor","prototype","tostring","valueof","hasownproperty"].includes(h[1].toLowerCase()),"header");
      const key=h[1],label=h[2]||"";
      need(!keys(schema).some(n=>key.toLowerCase()===n.toLowerCase()),"header");
      const values=[],units=new Set();
      let nums=0;
      for(const input of raw){
        const cell=input[k];
        need(typeof cell==="string"||natural(cell),"cell");
        const x=clean(String(cell)),m=amountRx.exec(x);
        if(m){
          const n=Number(m[1]);
          need(natural(n),"cell");
          values.push(n); nums++;
          units.add(m[2]||label);
        }else{
          need(/^[가-힣A-Za-z_][가-힣A-Za-z0-9_ -]{0,47}$/.test(x)&&
            !["null","na","nan","none","미상","결측"].includes(x.toLowerCase()),"cell");
          values.push(x);
        }
      }
      need(nums===0||nums===raw.length,"cell");
      need(units.size<=1&&(!label||units.has(label)),"unit");
      schema[key]={type:nums?"int":"text",unit:[...units][0]||""};
      for(let i=0;i<rows.length;i++)rows[i][key]=values[i];
      profile[key]=nums?[Math.min(...values),Math.max(...values)]:unique(values).slice(0,12);
    }
    return {schema,rows,profile};
  }
  function inputs(question,source) {
    if(source==null||typeof source==="string"&&!source.trim()){
      const raw=clean(question),lines=raw.split(/\r\n?|\n/);
      if(lines.length>1){
        if(lines.at(-1).trim().endsWith("?")&&!lines[0].trim().endsWith("?")){
          question=lines.pop(); source=lines.join("\n");
        }else { question=lines.shift(); source=lines.join("\n"); }
      }else if(raw.endsWith("?")&&raw.includes(". ")){
        const cut=raw.lastIndexOf(". ");
        source=raw.slice(0,cut); question=raw.slice(cut+2);
      }else{
        const pos=raw.indexOf("?");
        need(pos!==-1&&raw.slice(pos+1).trim(),"table");
        question=raw.slice(0,pos+1); source=raw.slice(pos+1);
      }
    }
    const q=clean(question).replace(/\s+/g," ");
    need(q.length>0&&q.length<=800,"input");
    return {q,...normalize(table(source))};
  }
  function pattern(p,flags="i"){return new RegExp(p,flags)}
  function findAll(text,p){return Array.from(text.matchAll(pattern(p,"gi")))}
  function range(m){return [m.index,m.index+m[0].length]}
  function literal(s){return s.replace(/[.*+?^$()|[\]\\]/g,"\\$&")}
  function tokenPattern(s){
    return "(?<![A-Za-z0-9가-힣_])"+literal(s)+"(?=$|[^A-Za-z0-9가-힣_]|"+L.particle+")";
  }
  function blank(text,spans){
    const c=text.split("");
    for(const [a,b] of spans)c.fill(" ",a,b);
    return c.join("");
  }
  function expand(q,schema,rows) {
    const definitions=[];
    for(let i=0;i<2;i++){
      const direct=pattern(L.term,"").exec(q)||pattern(L.altterm,"").exec(q);
      const m=direct||pattern(L.tailterm,"").exec(q);
      if(!m)break;
      const term=m[direct?1:2],meaning=m[direct?2:1],rest=q.slice(m[0].length);
      need(!own(schema,term)&&!meaning.includes(term)&&!rows.some(row=>Object.values(row).includes(term)),"meaning");
      need(!pattern(L.either+"|"+L.neg).test(meaning)&&!/(?:이고|면서|또|및|하고|[,])/.test(meaning),"logical");
      const matches=Array.from(rest.matchAll(pattern(tokenPattern(term),"g")));
      need(matches.length===1,"coverage");
      const a=matches[0].index;
      q=rest.slice(0,a)+meaning+" "+rest.slice(a+term.length);
      definitions.push({term,meaning,source:m[0].trim()});
    }
    return {q,definitions};
  }
  function mentions(q,symbols) {
    const seen=Array(q.length).fill(false),out=[];
    const ordered=unique(symbols).sort((a,b)=>b.length-a.length||(a<b?-1:a>b?1:0));
    for(const symbol of ordered)for(const m of findAll(q,tokenPattern(symbol))){
      const [a,b]=range(m);
      if(!seen.slice(a,b).some(Boolean)){
        seen.fill(true,a,b);
        out.push([a,b,symbol]);
      }
    }
    return out.sort((x,y)=>x[0]-y[0]);
  }
  function anchor(q,names,a,b,allowed) {
    let best=null,score=Infinity;
    for(const name of names){
      const [i,j,k]=name;
      if(!allowed.includes(k)||!(j<=a||i>=b))continue;
      const gap=j<=a?q.slice(j,a):q.slice(b,i);
      const cost=gap.length*2+Number(i>=b);
      if(gap.length<=24&&!/[,.;!?。]|\d/.test(gap)&&cost<score){best=name;score=cost}
    }
    return best;
  }
  function number(words,m) {
    let [a,b]=range(m),op=null;
    const pre=words.slice(0,a),post=words.slice(b);
    for(const [kind,p] of L.prefix){
      const v=pattern("(?:"+p+")\\s*$").exec(pre);
      if(v){op=kind; a=v.index; break;}
    }
    for(const [kind,p] of L.suffix){
      const v=pattern("^\\s*(?:"+p+")").exec(post);
      if(v){
        if(!op||kind!=="eq"){need(!op||kind===op,"number");op=kind;}
        b+=v[0].length;
        break;
      }
    }
    if(!op&&pattern("^\\s*에서\\s*[0-9][0-9,]*\\s*(?:"+L.unit+")?\\s*까지").test(post)){
      op="ge";b+=/^\s*에서/.exec(post)[0].length;
    }
    const n=Number(m[1].replaceAll(",",""));
    need(op&&natural(n),"number");
    return [a,b,op,n,m[2]||""];
  }
  function readable(word) {
    let todo=[word];
    if(terms.has(word))return true;
    for(let step=0;step<2;step++){
      const next=new Set();
      for(const token of todo)for(const end of L.ends)if(token.length>end.length&&token.endsWith(end)){
        const t=token.slice(0,-end.length);
        if(terms.has(t))return true;
        next.add(t);
      }
      todo=[...next];
    }
    return false;
  }

  function plain(input,schema,rows){
    const S=L.style,vocab=unique([...keys(schema),...rows.flatMap(r=>Object.values(r).filter(v=>typeof v==="string"))]);
    let text=input.replace(pattern(S.quoted,"g"),(raw,name)=>vocab.includes(name)?name:raw);
    text=text.replace(pattern(S.annotation,"g"),(_,key,unit)=>{
      need(own(schema,key)&&schema[key].unit===unit,"unit");
      return key;
    });
    text=text.replace(pattern(S.quoted,"g"),(raw,name)=>vocab.includes(name)?name:raw);
    for(const marker of [S.greeting,S.intro,S.source,S.topic,S.source,S.opening]){
      const match=pattern(marker).exec(text);
      if(!match)continue;
      const hits=mentions(match[0],vocab);
      const later=mentions(text.slice(match[0].length),vocab).map(t=>t[2]);
      const repeated=marker===S.intro&&hits.length&&hits.every(t=>schema[t[2]]?.type==="int"&&later.includes(t[2]));
      if((!hits.length||repeated)&&!pattern(L.block+"|"+S.alert+"|"+L.unsupported).test(match[0].replace(pattern(S.meta,"g"),""))){
        text=text.slice(match[0].length).trim();
      }
    }
    need(!pattern(S.scope,"").test(text),"coverage");
    const scalar=pattern(S.globalvalue,"").exec(text);
    if(scalar&&schema[scalar[1]]?.type==="int"&&mentions(scalar[0],vocab).length===1)
      text="전체 "+scalar[1]+" "+scalar[2]+text.slice(scalar[0].length);
    const outer=pattern(L.plan.by,"").exec(text);
    if(outer&&schema[outer[1]]?.type==="text"){
      const trailer=pattern(S.groupend,"").exec(text);
      if(trailer&&!mentions(trailer[0],vocab).length)text=text.slice(0,trailer.index)+".";
    }else{
      const inner=pattern(S.interior,"").exec(text);
      if(inner&&schema[inner[2]]?.type==="text"&&mentions(inner[1],vocab).length&&
         !/마다|별로|별\s|\/|또는|거나|혹은|전체|제외|빼고|중복/.test(inner[1]))
        text=inner[2]+inner[3]+" "+inner[1]+" "+text.slice(inner[0].length);
    }
    const heads=pattern(S.columns,"").exec(text);
    if(heads){
      const fields=heads[1].split(/\s*,\s*/);
      need(fields.length===keys(schema).length&&same([...fields].sort(),keys(schema).sort()),"field");
      text=text.slice(heads[0].length).trim();
    }
    const dup=pattern(S.dup,"").exec(text)||pattern(S.same,"").exec(text);
    if(dup&&!mentions(dup[0],vocab).length&&/중복|고유|서로\s*다른/.test(text.slice(dup[0].length)))
      text=text.slice(dup[0].length).trim();
    const end=pattern(S.close,"").exec(text);
    if(end&&!mentions(end[0],vocab).length){
      const phrase=/^(더해|합산해)/.test(end[0])?" 합산해줘.":/^세어/.test(end[0])?" 세어줘.":/^보여/.test(end[0])?" 보여줘.":" 알려줘.";
      text=text.slice(0,end.index).trim()+phrase;
    }
    const name=pattern(S.counthead,"").exec(text);
    if(name&&S.nouns.includes(name[1])&&schema[name[1]]?.type==="text"&&
       !/서로\s*다른|중복|고유|종류|별로|마다/.test(text)&&text.split(name[1]).length===2&&
       !rows.some(r=>Object.values(r).includes(name[1])))
       text=text.slice(0,name.index)+"항목"+text.slice(name.index+name[1].length);
    const order=pattern(S.ordered,"").exec(text);
    if(order&&/넘는|넘은|미만인|초과인|이상인|이하인/.test(text.slice(0,order.index)))
      text=text.slice(0,order.index)+" 것 중에서 "+text.slice(order.index+order[0].length);
    const all=pattern(S.allrows,"").exec(text);
    if(all&&schema[all[1]]?.type==="text")text="전체 "+text.slice(all[0].length);
    if(pattern(S.direct,"").test(text)){
      const found=mentions(text,vocab);
      if(found.length===1&&found[0][0]===0&&schema[found[0][2]]?.type==="int")text="전체 "+text;
    }
    const measure=pattern(S.measure,"").exec(text);
    if(measure&&/(?:가장|제일)\s*(?:많|큰|작|적|긴|짧|낮|높)|최[대댓소솟]값|중앙값|합계|총합/.test(text.slice(0,measure.index))){
      const seen=unique(mentions(text.slice(0,measure.index),vocab).map(t=>t[2]).filter(k=>schema[k]?.type==="int"));
      if(seen.length===1){
        need(schema[seen[0]].unit===measure[1],"unit");
        text=text.slice(0,measure.index).trim()+" 알려줘.";
      }
    }
    return text.trim();
  }
  function prepare(q,schema,rows) {
    const rule=L.plan,match=(x,t)=>pattern(rule[x],"").exec(t),n=v=>rule.numerals[v]||Number(v);
    const group=match("by",q),scale=match("scale",q);
    if(!group&&!scale)return [q,null];
    let rest,tag;
    if(group){
      const by=group[1];
      rest=q.slice(group[0].length);
      if(/^(?:명부|대장|목록|자료|보고서|일지)(?:야|입니다)[.!]/.test(rest))return [q,null];
      need(own(schema,by)&&schema[by].type==="text","field");
      const normal=match("trim",rest),take=normal||match("revtrim",rest);
      if(take){
        const direction=["낮은","작은","적은","짧은"].includes(take[normal?1:2])?"min":"max",rank=take[normal?2:1];
        need(own(schema,rank)&&schema[rank].type==="int","field");
        tag={op:"trim",by,rank,direction,n:n(take[3]),source:(group[0]+take[0]).trim()};
        rest=rest.slice(take[0].length).replace(pattern(rule.order,""),"").replace(pattern(rule.tie,""),"").replace(pattern(rule.single,""),"");
      }else tag={op:"group",by,source:group[0].trim()};
    }else{
      const fact=read(scale[1]+"인 기록이 몇 건이야?",schema,rows);
      need(fact.mode==="count"&&fact.facts.length===1&&!fact.definitions.length,"logical");
      const gate=fact.facts[0];
      need(gate.group==="all"&&!gate.negative,"logical");
      need(scale[4]==null||scale[4]===gate.field,"field");
      const count=n(scale[3]);
      need(count>=2,"number");
      tag={op:"scale",rank:scale[2],gate,n:count,source:scale[0].trim()};
      rest=q.slice(scale[0].length);
      const requested=pattern(L.style.totalof,"").exec(rest);
      if(requested&&own(schema,requested[1])&&requested[1]===tag.rank)rest=requested[1]+" 합계";
    }
    return ["전체 "+rest,tag];
  }
  function extract(input,schema,rows){
    const cleanText=plain(input,schema,rows);
    const [q,plan]=prepare(cleanText,schema,rows),guide=read(q,schema,rows);
    if(cleanText!==input)guide.reworded=cleanText;
    if(plan){
      need(["count","sum","min","max","distinct","median"].includes(guide.mode),"action");
      if(plan.op!=="group")need(guide.target===plan.rank&&guide.mode==="sum"&&!guide.facts.length,"action");
      guide.plan=plan;
    }
    return guide;
  }
  function read(original,schema,rows) {
    const {q,definitions}=expand(original,schema,rows);
    const labels=new Map(), numbers=keys(schema).filter(k=>schema[k].type==="int");
    for(const field of keys(schema))if(schema[field].type==="text"){
      for(const val of unique(rows.map(r=>r[field]))){
        if(!labels.has(val))labels.set(val,[]);
        labels.get(val).push(field);
      }
    }
    const tokens=mentions(q,[...keys(schema),...labels.keys()]).filter(([a,b,x])=>
      !(x==="중"&&a>0&&/^에(?:서)?\s/.test(q.slice(b))&&!/(?:=|이|가|은|는)\s*$/.test(q.slice(0,a))));
    let names=tokens.filter(t=>own(schema,t[2]));
    const values=tokens.filter(t=>labels.has(t[2]));
    need(!names.some(t=>values.includes(t)),"field");
    const ranges=tokens.map(t=>t.slice(0,2));
    const qualifiers={"초":"시간","분":"시간","시간":"시간","h":"시간","명":"인원"};
    for(const [,b,k] of names){
      const extra=qualifiers[schema[k].unit];
      if(extra&&!own(schema,extra)){
        const more=pattern("^\\s+"+extra+"(?=[이가은는을를의]|\\s|$)","").exec(q.slice(b));
        if(more)ranges.push([b,b+more[0].length]);
      }
    }
    const header=pattern(L.preface,"").exec(q);
    if(header&&values.some(t=>t[0]<header[0].length))
      need(!(/(?:자료|장부|명단|명부|대장|시트)(?:야|입니다)[.?!]$/.test(header[0])&&
        /전체|모든|전부|모두/.test(q.slice(header[0].length))),"meaning");
    if(header&&!pattern(L.prealert+"|"+L.block+"|"+L.neg).test(header[0])&&!values.some(t=>t[0]<header[0].length)){
      if(!names.some(t=>t[0]<header[0].length)||/[를을]\s*(?:볼게|확인할게)/.test(header[0])){
        ranges.push(range(header));names=names.filter(t=>t[0]>=header[0].length);
      }
    }
    const surface=blank(q,ranges);
    need(!pattern(L.block).test(surface),"operation");
    need(!pattern(L.style.restrict,"").test(surface),"coverage");
    need(!pattern(L.unsupported).test(surface),"meaning");
    const modes={};
    for(const [mode,p] of L.actions){
      const hits=findAll(surface,p);
      if(hits.length)modes[mode]=hits;
    }
    if(!keys(modes).length&&own(schema,"이름")&&/이름[을를]\s*(?:알려|찾아)/.test(q))
      modes.list=findAll(surface,"(?:알려|찾아)(?:줘|주세요|주라)?");
    if(modes.distinct)delete modes.count;
    if(keys(modes).length>1)delete modes.list;
    need(keys(modes).length===1,"action");
    const mode=keys(modes)[0],hits=modes[mode],actions=hits.map(range);
    ranges.push(...actions);
    const words=blank(surface,actions);
    const facts=[],bound=new Set();
    function add(a,b,field,op,value,name) {
      if(name)bound.add(name);
      facts.push({a,b,field,op,value,source:q.slice(a,b),negative:false,group:"all"});
    }
    for(const [a,b,value] of values) {
      const allowed=labels.get(value),name=anchor(q,names,a,b,allowed);
      need(name||allowed.length===1,"field");
      add(a,b,name?name[2]:allowed[0],"eq",value,name);
      if(name&&name[1]<=a&&/^\s*(?:=|==|equal to)\s*$/i.test(q.slice(name[1],a)))ranges.push([name[1],a]);
    }
    for(const name of names){
      const [,stop,k]=name;
      for(const [meaning,domain] of L.verbs){
        const m=pattern("^(?:이|가|을|를|은|는)?\\s+("+meaning+")(?=[,.!?]|\\s|$)","").exec(q.slice(stop));
        if(!m)continue;
        const allowed=domain.filter(v=>labels.has(v)&&labels.get(v).includes(k));
        const b=stop+m[0].length,a=b-m[1].length;
        if(allowed.length===1&&!values.some(t=>t[0]<b&&t[1]>a)){
          add(a,b,k,"eq",allowed[0],name);ranges.push([a,b]);
        }
        break;
      }
    }
    for(let i=1;i<names.length;i++){
      const left=names[i-1],right=names[i],k=left[2],h=right[2];
      const between=q.slice(left[1],right[0]).trim();
      let end=right[1],op=null;
      if(between==="보다"){
        for(const [c,p] of L.rev){
          const m=pattern("^(?:이|가|은|는)?\\s*(?:"+p+")","").exec(q.slice(end));
          if(m){end+=m[0].length;op=c==="gt"?"lt":"gt";break}
        }
      }else if(own(L.symbols,between))op=L.symbols[between];
      else if(["이","가","은","는",""].includes(between)){
        for(const [c,p] of L.relations){
          const m=pattern("^\\s*(?:"+p+")","").exec(q.slice(end));
          if(m){end+=m[0].length;op=c;break}
        }
      }
      if(op){
        need(k!==h&&numbers.includes(k)&&numbers.includes(h),"field");
        need(schema[k].unit===schema[h].unit,"unit");
        need(!bound.has(left)&&!bound.has(right),"logical");
        add(left[0],end,k,op,"$"+h,left);
        bound.add(right);
        ranges.push([left[0],end]);
      }
    }
    const consumed=[];
    for(const m of words.matchAll(qtyRx)){
      const [a,b,op,value,unit]=number(words,m);
      need(!consumed.some(([u,v])=>a<v&&b>u),"number");
      let name=anchor(q,names,a,b,numbers),k;
      const left=names.filter(t=>t[1]<=a&&numbers.includes(t[2])&&/^\s*(?:[이가은는을를]|is)?\s*$/i.test(q.slice(t[1],a)));
      if(left.length)name=left.at(-1);
      if(name&&name[0]>=b&&q.slice(b,name[0]).trim())name=null;
      if(consumed.length&&/^\s*(?:이고|이며|이면서|(?:이)?고|이면|면서|and|or|또는|거나|이거나|[,])?\s*$/i.test(q.slice(consumed.at(-1)[1],a))){
        k=facts.at(-1).field;name=null;
      }else if(name) k=name[2];
      else {
        const fields=numbers.filter(n=>unit&&schema[n].unit===unit);
        need(fields.length===1,"field");k=fields[0];
      }
      need(!unit||!schema[k].unit||unit===schema[k].unit,"unit");
      for(const prev of facts)if(prev.field===k&&unit&&prev.unit)need(prev.unit===unit,"unit");
      add(a,b,k,op,value,name);facts.at(-1).unit=unit;
      consumed.push([a,b]);
    }
    ranges.push(...consumed);
    facts.sort((x,y)=>x.a-y.a);
    need(facts.length<=9,"budget");
    let target="";
    if(mode==="list"){
      const choices=unique(names.filter(t=>!bound.has(t)).map(t=>t[2]));
      need(choices.length<=1,"action");
      if(choices.length)target=choices[0];
      else if(q.includes("누구")||q.includes("誰")){need(own(schema,"이름"),"field");target="이름";}
    }else if(mode!=="count"){
      const eligible=mode==="distinct"?keys(schema):numbers;
      const all=names.filter(n=>eligible.includes(n[2]));
      let options=all.filter(n=>!bound.has(n));
      if(!options.length)options=all;
      need(unique(options.map(n=>n[2])).length===1,"action");
      target=options[0][2];
    }
    for(const t of names)if(!bound.has(t)&&t[2]!==target)need(facts.some(f=>f.field===t[2]),"coverage");
    const masked=blank(q,ranges),links=new Set();
    let prev=-2;
    for(const m of findAll(masked,L.either)){
      const [a,b]=range(m);
      const i=facts.findLastIndex(f=>f.b<=a),j=facts.findIndex(f=>f.a>=b);
      need(i>=0&&j===i+1&&(!links.size||i===prev+1),"logical");
      need(!/[,.;?!]/.test(q.slice(facts[i].b,facts[j].a)),"logical");
      if(facts[i].field!==facts[j].field&&facts[i].op==="eq"&&facts[j].op==="eq")
        need(!/^\s*(?:이?나|또는|혹은|\/|or)\s*$/i.test(q.slice(facts[i].b,facts[j].a)),"field");
      links.add(i);links.add(j);prev=i;ranges.push([a,b]);
    }
    for(const m of findAll(masked,L.neg)){
      const [a,b]=range(m),prefix=m[0].charCodeAt(0)<128;
      const i=prefix?facts.findIndex(f=>f.a>=b):facts.findLastIndex(f=>f.b<=a);
      need(i>=0,"logical");
      const f=facts[i],gap=prefix?q.slice(b,f.a):q.slice(f.b,a);
      need(gap.length<=24&&!/[,.;?!]/.test(gap)&&!f.negative,"logical");
      f.negative=true;f.negative_source=q.slice(a,b);ranges.push([a,b]);
    }
    for(let i=1;i<facts.length;i++){
      const f=facts[i],prev=facts[i-1];
      if(f.negative&&prev.field===f.field&&f.op==="eq"&&prev.op==="eq"&&/^\s*(?:와|과|및|하고|이랑|랑)\s*$/.test(q.slice(prev.b,f.a))){
        prev.negative=true;prev.negative_source=f.negative_source;
      }
    }
    if(links.size){
      const negative=[...links].filter(i=>facts[i].negative);
      if(negative.length){
        need(negative.length===1&&negative[0]===Math.max(...links)&&unique([...links].map(i=>facts[i].field)).length===1,"logical");
        for(const i of links){
          facts[i].negative=true;
          facts[i].negative_source=facts[negative[0]].negative_source;
        }
      }else for(const i of links)facts[i].group="any";
    }
    if(links.size&&unique([...links].map(i=>facts[i].field)).length!==1){
      const lo=Math.min(...links),hi=Math.max(...links);
      for(const [i,j] of [[lo-1,lo],[hi,hi+1]]){
        if(i<0||j>=facts.length||facts[i].negative||facts[j].negative)continue;
        const gap=q.slice(facts[i].b,facts[j].a);
        if(!pattern(L.group_end,"").test(gap))need(!pattern(L.combine).test(gap),"logical");
      }
    }
    for(let j=1;j<facts.length;j++){
      const f=facts[j];
      if(!f.negative||links.has(j)||facts[j-1].negative)continue;
      const gap=q.slice(facts[j-1].b,f.a);
      if(pattern(L.group_end,"").test(gap)||!pattern(L.conjunct).test(gap))continue;
      if(["배제","이 아닌","가 아닌","아닌"].includes(f.negative_source)&&links.has(j-1)&&
        unique([...links].map(i=>facts[i].field)).length===1&&![...links].some(i=>facts[i].field===f.field))continue;
      need(j===1&&facts.length===2&&!links.size&&"제빼세뺀".includes(f.negative_source[0]),"logical");
      const reverse={ge:"lt",le:"gt",lt:"ge",gt:"le",eq:"ne",ne:"eq"};
      for(const r of facts)Object.assign(r,{op:reverse[r.op],negative:false,group:"any",complement:f.negative_source});
    }
    for(const f of facts)if(f.negative)f.group="exclude";
    const rest=blank(q,ranges).toLowerCase()
      .replace(/(?:중복\s*(?:없이|을\s*제외|제거)|한\s*번씩?만|겹쳐도|하나로|세어|모두|한\s*번|몇\s*(?:군데|명|건|개|팀|곳|줄|행|대|종|번|가지))/g," ")
      .replace(/최솟값|최댓값|최대값|최소값|(?:있|없)는\s*대로/g," ");
    need(!pattern(L.bound).test(rest),"number");
    need(!/\d|[&|/]|(?:이외|외에는|말고|예외로|빼면|외의)|\b(?:unless|except|not|or)\b/i.test(rest),"coverage");
    need(!/[^가-힣A-Za-z\s.,!?'"‘’“”·…:~]/.test(rest),"coverage");
    for(const word of rest.match(/[가-힣a-z]+/g)||[]){
      if(!readable(word)){
        const issue=new Hold("coverage");issue.word=word.slice(0,30);throw issue;
      }
    }
    need(facts.length||/전체|모든|모두|전부|총합|\ball\b/i.test(q),"meaning");
    for(const f of facts){delete f.a;delete f.b}
    return {mode,target,action:hits[0][0],facts,definitions};
  }

  const groups=["all","any","exclude"];
  const ops={"=":(x,y)=>x===y,"!=":(x,y)=>x!==y,"<":(x,y)=>x<y,"<=":(x,y)=>x<=y,">":(x,y)=>x>y,">=":(x,y)=>x>=y};
  const ref=v=>typeof v==="string"&&v.startsWith("$");
  const resolve=(x,r)=>ref(x)?r[x.slice(1)]:x;
  const compare=([k,op,v],r)=>ops[op](r[k],resolve(v,r));
  function candidate(raw,schema) {
    need(obj(raw)&&same(keys(raw).sort(),["all","any","exclude","mode","target"]),"candidate");
    const mode=raw.mode;
    let target=raw.target;
    need(typeof mode==="string"&&own(data.titles,mode)&&typeof target==="string","candidate");
    if(mode==="count"||mode==="list"&&!target){
      need(!target||own(schema,target),"candidate");target="";
    }else need(own(schema,target)&&(["distinct","list"].includes(mode)||schema[target].type==="int"),"candidate");
    const rule={mode,target};
    let size=0;
    for(const group of groups){
      const tests=raw[group];
      need(Array.isArray(tests)&&tests.length<=9,"candidate");
      size+=tests.length;
      rule[group]=tests.map(test=>{
        need(Array.isArray(test)&&test.length===3,"candidate");
        let [field,op,x]=test;
        need(typeof field==="string"&&own(schema,field)&&typeof op==="string"&&own(ops,op),"candidate");
        if(ref(x)){
          const v=x.slice(1);
          need(own(schema,v)&&v!==field&&schema[field].type==="int"&&same(schema[field],schema[v]),"candidate");
        }else if(schema[field].type==="int"){
          if(typeof x==="string"&&/^[0-9]{1,10}$/.test(x))x=Number(x);
          need(natural(x),"candidate");
        }else need(typeof x==="string"&&x.length>=1&&x.length<=48&&!/[\p{C}\p{Zl}\p{Zp}]/u.test(x)&&["=","!="].includes(op),"candidate");
        return [field,op,x];
      });
    }
    need(size<=9,"candidate");
    return rule;
  }
  function matches(rule,row) {
    return rule.all.every(t=>compare(t,row))&&(!rule.any.length||rule.any.some(t=>compare(t,row)))&&!rule.exclude.some(t=>compare(t,row));
  }
  function admissible(guide,row) {
    let one=false,any=false;
    for(const f of guide.facts){
      const x=row[f.field],n=resolve(f.value,row);
      let hit;
      if(f.op==="eq"||f.op==="ne")hit=(x===n)!==(f.op==="ne");
      else if(f.op==="lt"||f.op==="le")hit=x<=n-Number(f.op==="lt");
      else hit=x>=n+Number(f.op==="gt");
      if(f.group==="any"){any=true;one=one||hit}
      else if(hit===(f.group==="exclude"))return false;
    }
    return !any||one;
  }
  function middle(values,proof=false) {
    if(!values.length)return null;
    const rank=k=>{
      let lo=Math.min(...values),hi=Math.max(...values);
      while(lo<hi){
        const m=Math.floor((lo+hi)/2);
        if(values.filter(x=>x<=m).length>k)hi=m;else lo=m+1;
      }
      return lo;
    };
    const n=values.length,a=Math.floor(n/2),b=Math.floor((n-1)/2);
    if(proof)return (rank(a)+rank(b))/2;
    const nums=[...values].sort((x,y)=>x-y);
    return (nums[a]+nums[b])/2;
  }
  function bucket(key,rows,ids){
    const ordered=new Map();
    for(const i of ids){
      const x=rows[i][key];
      if(!ordered.has(x))ordered.set(x,[]);
      ordered.get(x).push(i);
    }
    return ordered;
  }
  function batch(g,rows,ids,proof=false){
    const fold=proof?reference:aggregate,p=g.plan,k=g.target;
    if(!p)return [fold(g,rows,ids),ids];
    if(p.op==="group"){
      const groups=proof?unique(ids.map(i=>rows[i][p.by])).map(x=>[x,ids.filter(i=>rows[i][p.by]===x)]):
        [...bucket(p.by,rows,ids)];
      return [Object.fromEntries(groups.map(([x,group])=>[x,fold(g,rows,group)])),ids];
    }
    if(p.op==="scale"){
      const f=p.gate;
      let sum=0;
      if(proof){
        const on=ids.filter(i=>admissible({facts:[f]},rows[i]));
        sum=ids.reduce((s,i)=>s+rows[i][k],0)+(p.n-1)*on.reduce((s,i)=>s+rows[i][k],0);
      }else{
        const symbols={eq:"=",ne:"!=",lt:"<",le:"<=",gt:">",ge:">="};
        for(const i of ids)sum+=rows[i][k]*(compare([f.field,symbols[f.op],f.value],rows[i])?p.n:1);
      }
      return [sum,ids];
    }
    need(p.op==="trim","unverified");
    let chosen;
    if(proof){
      chosen=[...ids];
      for(const v of unique(ids.map(i=>rows[i][p.by])).sort()){
        for(let t=0;t<p.n;t++){
          const group=chosen.filter(i=>rows[i][p.by]===v);
          if(!group.length)break;
          const wanted=(p.direction==="min"?Math.min:Math.max)(...group.map(i=>rows[i][k]));
          const remove=group.find(i=>rows[i][k]===wanted);
          chosen.splice(chosen.indexOf(remove),1);
        }
      }
    }else{
      const dropped=new Set();
      for(const indices of bucket(p.by,rows,ids).values()){
        const order=indices.sort((a,b)=>(p.direction==="max"?-1:1)*(rows[a][k]-rows[b][k]));
        for(const i of order.slice(0,p.n))dropped.add(i);
      }
      chosen=ids.filter(i=>!dropped.has(i));
    }
    return [fold(g,rows,chosen),chosen];
  }
  function batches(g,schema,profile,good){
    if(!g.plan&&g.mode!=="median")return [];
    const base=good[0],key=g.target,variants=[base];
    if(key&&schema[key].type==="int"){
      for(const n of [0,2,8,17,19]){
        const alt={...base,[key]:n};
        if(admissible(g,alt))variants.push(alt);
      }
    }
    if(g.plan?.by){
      const k=g.plan.by,v=profile[k].find(x=>x!==base[k])||"다른그룹";
      for(const row of [...variants]){
        const alt={...row,[k]:v};
        if(admissible(g,alt))variants.push(alt);
      }
    }
    for(const r of [...good.slice(0,3),...good.slice(-3)])if(!variants.some(v=>same(v,r)))variants.push(r);
    return [[base],[base,base],variants,[...variants].reverse(),[...Array(9).fill(base),...variants],
            [...variants,base,base]];
  }
  function probe(g,tests,draft){
    let example=null;
    for(const rows of tests){
      const indices=rows.map((r,i)=>i),wanted=batch(g,rows,indices,true);
      need(same(wanted,batch(g,rows,indices)),"unverified");
      if(draft&&!example){
        const earlier=original(draft,rows);
        if(!same(earlier.value,wanted[0]))example={kind:"aggregation",rows,predicted:earlier.value,required:wanted[0]};
      }
    }
    return example;
  }
  function aggregate({mode,target},rows,indices) {
    if(mode==="list")return indices.map(i=>target?rows[i][target]:i+1);
    if(mode==="count")return indices.length;
    const values=indices.map(i=>rows[i][target]);
    if(mode==="median")return middle(values);
    if(mode==="distinct")return unique(values).length;
    if(mode==="sum")return values.reduce((a,b)=>a+b,0);
    if(!indices.length)return null;
    return mode==="min"?Math.min(...values):Math.max(...values);
  }
  function reference({mode,target},rows,indices) {
    if(mode==="median")return middle(indices.map(i=>rows[i][target]),true);
    const seen=new Set();
    let value=mode==="list"?[]:mode==="max"||mode==="min"?null:0;
    for(const i of indices){
      const x=rows[i][target];
      if(mode==="list")value.push(target?x:i+1);
      else if(mode==="count")value++;
      else if(mode==="sum")value+=x;
      else if(mode==="distinct"){
        if(!seen.has(x)){seen.add(x);value++;}
      }else if(value===null||(mode==="min"?x<value:x>value))value=x;
    }
    return value;
  }
  function partition(guide,schema,profile,draft=null){
    const cuts=Object.fromEntries(keys(schema).map(k=>[k,new Set()]));
    const coupled=new Set();
    function add(k,v){
      if(ref(v)){coupled.add(k);coupled.add(v.slice(1));}
      else cuts[k].add(v);
    }
    for(const f of guide.facts)add(f.field,f.value);
    if(guide.plan?.op==="scale")add(guide.plan.gate.field,guide.plan.gate.value);
    if(draft)for(const g of groups)for(const [k,op,v] of draft[g])add(k,v);
    const borders=unique([0,limit,...[...coupled].flatMap(k=>[...cuts[k]])]).sort((a,b)=>a-b);
    const samples=new Set(borders);
    for(let i=1;i<borders.length;i++){
      const lo=borders[i-1],hi=borders[i];
      for(let j=lo+1;j<Math.min(hi,lo+coupled.size+1);j++)samples.add(j);
    }
    let total=1;
    const choices=keys(schema).map((k,j)=>{
      const cut=cuts[k];
      let result;
      if(coupled.has(k))result=[...samples].sort((x,y)=>x-y);
      else if(schema[k].type==="int"){
        if(cut.size)result=unique([0,limit,...[...cut].flatMap(n=>[n-1,n,n+1].filter(natural))]).sort((x,y)=>x-y);
        else result=[j+1];
      }else{
        let other="기타";
        while(cut.has(other))other+="X";
        other=profile[k].find(x=>!cut.has(x))||other;
        result=unique([...cut,other]).sort();
      }
      total*=result.length;need(total<=4096,"budget");
      return [k,result];
    });
    let rows=[{}];
    for(const [k,values] of choices)rows=rows.flatMap(r=>values.map(v=>({...r,[k]:v})));
    return rows;
  }
  function features(guide){
    const gates=[];
    for(const f of guide.facts){
      const options=typeof f.value==="number"||ref(f.value)?["=","<","<="]:["="];
      for(const op of options){
        const triple=[f.field,op,f.value];
        if(!gates.some(t=>same(t,triple)))gates.push(triple);
      }
    }
    return gates;
  }
  function vector(gates,row){return gates.map(t=>compare(t,row))}
  function classify(tree,bits){
    while(Array.isArray(tree))tree=tree[1+Number(bits[tree[0]])];
    return tree;
  }
  function grow(memory,columns){
    const label=memory[0].y;
    if(memory.every(e=>e.y===label))return label;
    let best=null;
    for(const j of columns){
      const groups=[[],[]];
      for(const r of memory)groups[Number(r.x[j])].push(r);
      if(groups.some(p=>!p.length))continue;
      const cost=groups.reduce((acc,p)=>{
        const yes=p.filter(r=>r.y).length;
        return acc+Math.min(yes,p.length-yes);
      },0);
      const balance=Math.abs(groups[0].length-groups[1].length);
      if(!best||cost<best.cost||cost===best.cost&&balance<best.balance)best={j,groups,cost,balance};
    }
    need(best,"unverified");
    const remaining=columns.filter(i=>i!==best.j);
    return [best.j,...best.groups.map(part=>grow(part,remaining))];
  }
  function induce(guide,points,truth,initial){
    const gates=features(guide),bits=points.map(r=>vector(gates,r)),state=[],trace=[];
    let tree=true;
    if(initial!==null){state.push({x:bits[initial],y:truth[initial]});tree=truth[initial];}
    for(let i=0;i<=96;i++){
      const j=bits.findIndex((x,j)=>classify(tree,x)!==truth[j]);
      if(j<0)return [{tree,gates},trace];
      need(i<96&&!state.some(r=>same(r.x,bits[j])),"budget");
      const predicted=classify(tree,bits[j]);
      state.push({x:bits[j],y:truth[j]});
      trace.push({row:points[j],predicted,required:truth[j]});
      tree=grow(state,gates.map((_,i)=>i));
    }
    throw new Hold("budget");
  }
  const sameIntent=(x,y)=>!x.plan&&x.mode===y.mode&&x.target===y.target;
  function actionWitness(guide,schema,draft,accepted){
    if(sameIntent(guide,draft))return null;
    const base=accepted[0],probes=[base];
    keys(schema).forEach((k,j)=>{
      if(k!==guide.target&&k!==draft.target)return;
      for(const v of schema[k].type==="int"?[2+j,7+j]:["다른값","보조값"]){
        const newRow={...base,[k]:v};
        if(admissible(guide,newRow))probes.push(newRow);
      }
    });
    for(const r of accepted){
      if(probes.length>15)break;
      if([guide.target,draft.target].some(k=>k&&r[k]!==base[k]))probes.push(r);
    }
    for(const r of probes){
      for(const pack of [[r],[r,r],[base,r],[r,r,base]]){
        const ids=pack.map((_,i)=>i);
        const required=reference(guide,pack,ids),predicted=aggregate(draft,pack,ids);
        if(!same(required,predicted))return {kind:"aggregation",rows:pack,predicted,required};
      }
    }
    return null;
  }
  function compile(guide,schema,profile,raw){
    let draft=null,decision="absent",counterexample=null,initial=null,compared=0;
    if(raw!==null){
      try{draft=candidate(raw,schema);decision="consistent"}
      catch(e){if(!(e instanceof Hold))throw e;decision="invalid"}
    }
    const points=partition(guide,schema,profile),truth=points.map(r=>admissible(guide,r));
    need(truth.some(Boolean),"contradiction");
    need(guide.facts.length<=1||!truth.every(Boolean),"logical");
    const tests=batches(guide,schema,profile,points.filter((_,i)=>truth[i]));
    probe(guide,tests);
    if(draft){
      let trial=[];
      try{trial=partition(guide,schema,profile,draft)}
      catch(e){if(!(e instanceof Hold))throw e;decision="too_large"}
      compared=trial.length;
      for(const row of guide.plan?.op==="trim"?[]:trial){
        const predicted=matches(draft,row),required=admissible(guide,row);
        if(predicted!==required){
          counterexample={kind:"selection",row,predicted,required};
          const gates=features(guide),signature=vector(gates,row);
          initial=points.findIndex(r=>same(vector(gates,r),signature));
          need(initial>=0,"unverified");break;
        }
      }
      if(compared&&!counterexample){
        counterexample=tests.length?probe(guide,tests,draft):actionWitness(guide,schema,draft,trial.filter(r=>admissible(guide,r)));
        if(!counterexample&&!sameIntent(guide,draft))decision="different_intent";
      }
      if(counterexample)decision="refuted";
    }
    const [program,trace]=induce(guide,points,truth,initial);
    if(counterexample?.kind==="selection"){
      need(classify(program.tree,vector(program.gates,counterexample.row))===counterexample.required,"unverified");
    }
    return {program,checks:points.length,batch_checks:tests.length,compared,decision,proposal:draft,counterexample,
            refinements:trace.length,steps:trace.slice(0,4),positive:points[truth.indexOf(true)],
            negative:points[truth.indexOf(false)]??null};
  }
  function execute(guide,program,rows){
    const selected=[];
    rows.forEach((r,i)=>{
      const ok=classify(program.tree,vector(program.gates,r));
      need(ok===admissible(guide,r),"unverified");
      if(ok)selected.push(i);
    });
    const [value,order]=batch(guide,rows,selected);
    need(value!==null,"empty");
    need(same([value,order],batch(guide,rows,selected,true)),"unverified");
    return {value,selected:order.map(i=>i+1)};
  }
  // EMBED_ORDER
  function isOrder(question,source){
    if(source!=null&&!(typeof source==="string"&&!source.trim()))return false;
    if(typeof question!=="string"||!/순서|차례|순번/.test(question))return false;
    const lines=question.trimEnd().split(/\r?\n/);
    return !(lines.length>2&&(["\t","|",","].some(s=>lines.filter(x=>x.includes(s)).length>1)
      ||lines.slice(1).some(v=>/^\s*\d/.test(v))));
  }
  function run(question,source=null,draft=null){
    if(isMatch(question,source))return {result:matchResult(question,draft)};
    if(isOrder(question,source))return {result:orderResult(question,draft)};
    if(isPolicy(question,source))return {result:policyResult(question,draft)};
    try{
      const {q,schema,rows,profile}=inputs(question,source);
      const guide=extract(q,schema,rows);
      const audit=compile(guide,schema,profile,draft);
      const output=execute(guide,audit.program,rows);
      const result={version:data.version,question:q,schema,guide,audit,model:"off",reading:null,
                    rows:rows.length,records:rows,status:"SOLVED",...output};
      return {result,rows};
    }catch(e){
      if(!(e instanceof Hold))throw e;
      const result={status:"HOLD",reason:e.message,message:data.reasons[e.message]||data.reasons.meaning};
      if(e.word){result.unresolved=e.word;result.message="‘"+e.word+"’ "+result.message;}
      return {result};
    }
  }
  function proposalFromText(q,source) {
    const input=inputs(q,source);
    const guide=extract(input.q,input.schema,input.rows);
    const symbols={eq:"=",ne:"!=",lt:"<",le:"<=",gt:">",ge:">="};
    need(!guide.plan,"candidate");
    const result={mode:guide.mode,target:guide.target,all:[],any:[],exclude:[]};
    for(const f of guide.facts)result[f.group].push([f.field,symbols[f.op],f.value]);
    return result;
  }
  function original(rule,rows){
    const selected=rows.map((_,i)=>i).filter(i=>matches(rule,rows[i]));
    return {value:aggregate(rule,rows,selected),selected:selected.map(i=>i+1)};
  }
  function reason(guide,row){
    const normal={gt:">",lt:"<",ge:">=",le:"<=",eq:"=",ne:"!="};
    const failed=[],disjunction=[];
    for(const f of guide.facts){
      const hit=compare([f.field,normal[f.op],f.value],row);
      if(f.group==="any")disjunction.push(hit);
      else if(hit===(f.group==="exclude"))failed.push(f.field+(hit?" 제외":" 미충족"));
    }
    if(disjunction.length&&!disjunction.some(Boolean))failed.push("선택 조건 미충족");
    return failed;
  }
  return {run,inputs,isPolicy,isMatch,matchResult,matchProposal,isOrder,orderResult,extract,execute,compile,proposalFromText,same,stable,reason,original};
}
