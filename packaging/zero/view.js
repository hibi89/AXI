"use strict";
const ax=createZero(AX_DATA);
const get=id=>document.getElementById(id);
const node=(tag,text="")=>{const el=document.createElement(tag);el.textContent=text;return el};
const num=n=>n.toLocaleString("ko-KR");
const words=(row,plan)=>row.map((v,i)=>v?plan.names[i]+" "+num(v)+(plan.units[i]||"개"):"").filter(Boolean).join(", ")||"없음";
let snapshot=null, display="",revision=0;
function hide(isHold,message){
  snapshot=null;display="";revision++;
  get("loadStatus").textContent="";get("replayInfo").hidden=true;get("lab").replaceChildren();get("lab").hidden=true;
  get("hero").className=isHold?"hero hold":"hero wait";
  get("heading").textContent=isHold?"계산 보류":"재고 계산";
  get("badge").textContent=isHold?"입력 확인":"계산 전";
  get("amount").textContent="—";
  get("unit").textContent="";
  get("reason").textContent=message;
  get("detail").hidden=true;
  get("comparison").textContent="";get("changes").value="";get("series").open=false;
  for(const k of ["notice","printq","rows","claim","split","requirements"])get(k).replaceChildren();
}
function clearResult(){
  hide(false,"조건을 입력한 뒤 계산하고 검증하기를 눌러 주세요.");
  for (const b of document.querySelectorAll("[data-n]"))b.setAttribute("aria-pressed",String(get("q").value===AX_DATA.examples[+b.dataset.n]));
}
function render(out,claims){
  const q=get("q").value;
  const {plan,value:k,allocation,proof:p,left}=out;
  const count=plan.op&&AX_DATA.rules[plan.op];
  get("usage").hidden=!!count;
  get("moreLabel").textContent=count?"계산 근거 보기":"배분과 검산 근거 보기";
  get("printq").textContent=q;
  get("replayInfo").hidden=!(q===AX_DATA.replay.question&&JSON.stringify(out.sources)===JSON.stringify(AX_DATA.replay.sources));
  get("hero").className="hero";
  get("heading").textContent=count?count.title:"최대 제작 수량";
  get("amount").textContent=num(k);
  get("amount").className=k>999999?"long":"";
  get("unit").textContent=count?count.unit:"세트";
  get("badge").textContent=count?"수량 검산 완료":"배분 검산 완료";
  get("reason").replaceChildren();
  const detail=get("detail");detail.hidden=false;
  get("notice").textContent="";
  const text=[], lines=[];
  function add(label,value){
    const div=node("div");div.className="line";
    div.append(node("span",label),node("span",value));
    get("requirements").append(div);
    lines.push(label+" · "+value);
  }
  get("requirements").replaceChildren();
  get("needTitle").textContent=plan.slots?"한 세트에 필요한 재료":"제조법별 완성 수량";
  if(count){
    get("needTitle").textContent="입력 조건";
    get("reason").textContent=count.explanation;
    plan.names.forEach((name,i)=>add(name,num(plan.x[i])));
    for(const [name,v] of Object.entries(p))text.push(name+" · "+(v===null?"해당 없음":num(v)));
    text.push("",count.process?"계산 방법":"계산식",plan.names.map((name,i)=>"abcdefgh"[i]+" = "+name).join(", "),count.formula);
  }else if(plan.slots){
    const names=p.ids.map(i=>plan.names[i]).join(" + ");
    const u=plan.units[p.ids[0]]||"개";
    get("reason").append(node("b",num(k+1)+"세트"),"에 필요한 "+names+" 수량은 "+num(p.required)+u+"입니다. 보유량이 "+num(p.have)+u+"라서 ",node("b",num(p.required-p.have)+u+" 부족"),"합니다.");
    plan.slots.forEach(([mask,qty],j)=>{
      const list=plan.names.filter((_,i)=>mask&(1<<i));
      const label=list.join(" 또는 ");
      const suffix=plan.units[Math.log2(mask&-mask)]||"개";
      add(label,(list.length>1?"합계 ":"")+num(qty)+suffix);
      text.push(label+" → "+words(allocation[j],plan));
    });
    text.push("","수량을 제한하는 조건");
    for(const cut of p.cuts) {
      const used=cut.ids.map(i=>plan.names[i]).join(" + ");
      const total=cut.ids.reduce((v,i)=>v+plan.x[i],0);
      text.push("("+used+") "+num(total)+" ÷ "+num(cut.per)+" → 최대 "+num(Math.floor(total/cut.per))+"세트");
    }
  }else{
    get("reason").append(node("b",num(k+1)+"세트"),"를 만들 수 있는 두 제조법의 조합이 없습니다.");
    plan.recipes.forEach((row,j)=>{
      add((j+1)+"번 · "+words(row,plan),num(p.counts[j])+"세트");
      text.push((j+1)+"번 → "+words(allocation[j],plan));
    });
    if(p.min<=k+1&&p.max>=0)text.push("",num(k+1)+"세트를 만들려면 1번 방식이 최소 "+num(p.min)+"세트이면서 최대 "+num(p.max)+"세트여야 합니다. 두 조건이 겹치지 않습니다.");
    else text.push("","모든 세트에 가장 적게 드는 재료량만 계산해도 "+num(k+1)+"세트의 재고가 부족합니다.");
  }
  get("rows").replaceChildren();
  const summary=[];
  if(!count)plan.names.forEach((name,i)=>{
    const have=plan.x[i],used=have-left[i];
    const row=node("tr"),title=node("td",name+(plan.units[i]?" ("+plan.units[i]+")":""));
    const rail=node("div"),fill=node("span");rail.className="rail";
    fill.style.width=(have?100*used/have:0)+"%";rail.append(fill);title.append(rail);
    row.append(title,node("td",num(have)),node("td",num(used)),node("td",num(left[i])));
    get("rows").append(row);
    summary.push(name+" · 재고 "+num(have)+" / 사용 "+num(used)+" / 남음 "+num(left[i]));
  });
  get("split").textContent=(count?"":"전체 배분 내역\n")+text.join("\n");
  get("claim").hidden=!claims.length;
  const note=(claims.length>1&&new Set(claims).size===1&&claims[0]!==k?"모두 같은 오답입니다. ":"")+claims.map(v=>num(v)+(count?count.unit:"세트")+" 예상 → "+(v===k?"일치":count?num(Math.abs(k-v))+(v>k?"만큼 큼":"만큼 작음"):v>k?"재고 부족":"최대 "+num(k-v)+"세트 더 가능")).join(" · ");
  get("claim").textContent=note;
  snapshot=out;
  setupSeries(out);
  const analysis=labPanel(out.lab,out.sources,plan);
  display=[q,get("heading").textContent+" "+num(k)+get("unit").textContent,note,get("reason").textContent,analysis,...lines,...summary,get("split").textContent].filter(Boolean).join("\n");
}
function calculate(user=false){
  get("loadStatus").textContent="";
  const sources=get("formula").value.split(/\n/).map(x=>x.trim()).filter(Boolean);
  const raw=get("guess").value.trim();
  const claims=raw?raw.split(",").map(x=>x.trim()):[];
  if(sources.length>6||sources.some(x=>x.length>1024)){
    hide(true,"식은 1줄에 1개, 줄당 1,024자 이내로 최대 6개까지 입력할 수 있습니다.");
  }else if(claims.length>8||claims.some(s=>!/^[0-9]{1,13}$/.test(s)||+s>8e12)){
    hide(true,AX_DATA.reasons.proposal);
  }else{
    const out=makeRecord(get("q").value,claims.map(Number),sources,!!sources.length||get("labControls").open);
    if(out.status==="SOLVED")render(out,claims.map(Number));
    else hide(true,out.message);
  }
  if(user&&matchMedia("(max-width:830px)").matches)get("result").scrollIntoView({block:"start"});
}
function sample(i){
  get("problem").value="";
  get("q").value=AX_DATA.examples[i];get("guess").value=get("formula").value="";get("labControls").open=false;clearResult();calculate();
}
for(const b of document.querySelectorAll("[data-n]"))b.addEventListener("click",()=>sample(+b.dataset.n));
get("q").addEventListener("input",clearResult);
get("guess").addEventListener("input",clearResult);
get("formula").addEventListener("input",clearResult);
get("clear").onclick=()=>{get("problem").value="";get("q").value=get("guess").value=get("formula").value="";get("labControls").open=false;clearResult();get("q").focus()};
get("go").onclick=()=>calculate(true);
document.addEventListener("keydown",e=>{
  if(e.target===get("changes")){
    if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();get("compare").click();}
    return;
  }
  if(e.key==="Enter"&&(e.ctrlKey||e.metaKey||e.target===get("guess"))){
    e.preventDefault();calculate(true);
  }
});
get("copy").onclick=async()=>{
  if(!snapshot)return;
  const value=display+(snapshot.variations?"\n\n수량별 결과\n"+get("comparison").textContent:"");
  try {
    await navigator.clipboard.writeText(value);
    if(value.startsWith(display)&&snapshot)get("notice").textContent="결과를 복사했습니다.";
  }catch(_){
    const box=node("textarea");box.value=value;box.style.position="fixed";box.style.top="0";
    document.body.append(box);box.select();
    const copied=document.execCommand("copy");box.remove();
    get("notice").textContent=copied?"결과를 복사했습니다.":"이 브라우저에서 복사가 허용되지 않았습니다.";
  }
};
get("save").onclick=()=>{
  if(!snapshot)return;
  const a=node("a");
  const url=URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)],{type:"application/json"}));
  a.href=url;a.download="AX-ZERO-result.json";document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
  get("notice").textContent="입력과 계산 근거가 담긴 JSON 파일 저장을 요청했습니다.";
};
get("print").onclick=()=>{if(snapshot)window.print()};
const laboratory=counterLab(ax);
function labPanel(batch,sources,plan) {
  const count=plan.op&&AX_DATA.rules[plan.op];
  const box=get("lab");
  box.replaceChildren();
  box.hidden=!batch;
  if(!batch)return "";
  const result=[];
  const line=(tag,s,style="")=>{
    const e=node(tag,s);e.className=style;box.append(e);result.push(s);
  };
  line("h3",batch.microcases?"별도 입력 "+num(batch.microcases)+"건 독립 검산":"현재 입력만 검산");
  if(!batch.microcases)line("p","재료 종류나 사용량이 탐색 범위를 넘었습니다. 이 경우 다른 재고에서의 오답은 찾을 수 없습니다.");
  line("p",batch.symbols.join(", "));
  const joint=batch.shared;
  const show=(v)=>v===null?"계산 불가":String(v);
  const example=r=>r.x.map((k,i)=>plan.names[i]+" "+num(k)+(count?"":plan.units[i]||"개")).join(", ");
  if(joint){
    const unit=count?count.unit:"세트";
    const msg=joint.candidates.join("·")+"번 식이 "+example(joint)+"일 때 모두 "+show(joint.predicted)+unit+"로 계산했습니다. 검산 결과는 "+num(joint.actual)+unit+"입니다.";
    let reason="";
    if(plan.slots){
      const p=joint.certificate.proof;
      const u=plan.units[p.ids[0]]||"개";
      reason=" "+num(joint.actual+1)+"세트에 필요한 "+p.ids.map(i=>plan.names[i]).join(" + ")+" 수량은 "+num(p.required)+u+"이고 보유량은 "+num(p.have)+u+"입니다.";
    }
    line("p",msg+reason,"found");
  }
  if(sources.length>=2)line("p","둘 이상 같은 오답 "+num(batch.shared_cases)+"건 · 모두 같은 오답 "+num(batch.unanimous_cases)+"건");
  for(const [i,r] of batch.predictions.entries()){
    if(sources.indexOf(sources[i])!==i)continue;
    const slots=sources.map((s,k)=>s===sources[i]?k+1:0).filter(Boolean).join("·");
    line("code",slots+"번  "+sources[i]);
    if(r.status==="invalid")line("p","식을 읽을 수 없습니다. 기호와 변수 이름을 확인하세요.","found");
    else if(r.errors){
      const c=r.counterexample;
      line("p","현재 예상 "+show(r.predicted)+" · "+num(batch.tested)+"건 중 "+num(r.errors)+"건 불일치 또는 계산 불가. 예를 들어 "+example(c)+"일 때 예상 "+show(c.predicted)+", 실제 "+num(c.actual));
    }else line("p",num(batch.tested)+"건에서 일치했습니다. 확인한 범위에만 해당합니다.");
  }
  if(batch.active){
    const a=batch.active;
    line("p","재료량을 바꿔 가며 한 세트를 만들 수 있는지 "+num(a.queries)+"번 물어 최소 조합 "+num(a.minima)+"개를 찾았습니다.");
  }
  if(batch.boundary_probes>0)line("p","각 단계에서 결과가 달라질 수 있는 경계를 거꾸로 따라가 시작 수량 "+num(batch.boundary_probes)+"건을 추가로 검사했습니다.");
  if(batch.sequence){
    const s=batch.sequence;
    if(s.status==="checked")line("p","처음 65건으로 시작 수량 "+s.start+"부터 "+s.period+"씩 늘면 결과가 "+s.delta+"씩 변하는 규칙을 찾았습니다. 추가 "+num(batch.microcases-65)+"건에 맞아도 새 수량을 다시 검산합니다.","ok");
    if(s.status==="rejected")line("p","반복 가설 기각 · 수량 "+num(s.at)+"에서 예상 "+show(s.predicted)+", 실제 "+num(s.actual)+". 단계별 결과를 사용합니다.","found");
  }
  const item=batch.induced;
  if(item.formula){
    line("p","작은 입력과 결과에서 찾은 후보식","ok");
    line("code",item.formula);
    line("p","탐색 "+num(item.training)+"건 · 별도 검사 "+num(item.validation)+"건 · 현재 입력 확인. 다른 입력에서도 항상 맞는다는 보장은 없습니다.");
  }else{
    if(item.failure)line("p","처음 찾은 식은 "+example(item.failure)+"에서 "+show(item.failure.predicted)+"로 계산해 기각했습니다. 검산 결과는 "+num(item.failure.actual)+"입니다.","found");
    else line("p",item.status==="insufficient"?"비교할 수 있는 작은 사례가 부족합니다.":"사례만 보고 얻은 식을 채택할 수 없어 조건에서 다시 계산했습니다.");
  }
  if(batch.replacement===item.formula&&item.formula){
    line("p","입력 조건에서 계산한 식과도 일치합니다.");
  }else if(batch.replacement){
    line("p",count?"조건에서 찾은 계산 방법":"배분 조건에서 도출한 최대 수량 계산식","ok");
    line("code",batch.replacement);
  }else line("p","교정 방법은 두 제조법을 섞는 범위가 겹치는지 확인해 최대 제작 수를 찾는 것입니다.","ok");
  line("p","입력 조건에서 다시 계산한 수량을 최종 답으로 사용합니다.");
  return result.join("\n");
}
function makeRecord(q,claims,sources,runLab,legacy=false){
  const out=ax.answer(q);
  if(out.status!=="SOLVED")return out;
  const record={version:"AX ZERO 1.2",input:q,claims,sources,...out};
  if(runLab){
    try{record.lab=(legacy?counterLab(ax,true):laboratory).run(out,sources)}
    catch(_){return {status:"HOLD",message:"독립 검산이 완료되지 않았습니다. 조건과 식을 확인하세요."}}
  }
  return record;
}
function same(a,b){
  if(a===b)return true;
  if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;
  const keys=Object.keys(a);
  return keys.length===Object.keys(b).length&&keys.every(k=>Object.prototype.hasOwnProperty.call(b,k)&&same(a[k],b[k]));
}
function trySeries(record,raw,legacy=false){
  if(typeof raw!=="string"||!raw.trim()||raw.length>4600||raw.includes("\r"))throw Error(AX_DATA.reasons.vary);
  const rows=raw.trim().split("\n");
  if(rows.length>32)throw Error(AX_DATA.reasons.vary);
  const plan=record.plan,learned=record.lab||(legacy?counterLab(ax,true):laboratory).run(record,[]);
  const proposal=learned.active,formula=learned.induced.formula;
  const evaluate=plan.op&&formula?laboratory.compile(formula,plan.x.length):null;
  const results=[];
  for(const [ix,line] of rows.entries()){
    const parts=line.split(",").map(z=>z.trim()),x=parts.map(Number);
    if(x.length!==plan.names.length||parts.some(z=>!/^[0-9]{1,13}$/.test(z)||Number(z)>1e12))
      throw Error((ix+1)+"번째 줄 · "+AX_DATA.reasons.vary);
    const q={...plan,x};
    if(plan.op&&!ax.counts.accepts(plan.op,x,q))throw Error((ix+1)+"번째 줄 · 주기, 간격, 소모와 회복 조건을 확인하세요.");
    const proof=ax.solve(q);
    let method="original";
    try{
      if(proposal){
        const again=ax.solve({names:plan.names,x,[proposal.kind]:proposal.rows});
        method=again.value===proof.value?"reconstructed":"rejected";
      }else if(learned.sequence?.status==="checked"){
        method=extrapolate(learned.sequence,x[0])===proof.value?"periodic":"rejected";
      }else if(evaluate){
        method=evaluate(x)===BigInt(proof.value)?"induced":"rejected";
      }
    }catch(_){method="rejected"}
    results.push({x,method,...proof});
  }
  return {raw,results};
}
function showSeries(batch){
  const title=get("comparison");
  const unit=snapshot.plan.op?AX_DATA.rules[snapshot.plan.op].unit:"세트";
  const verbs={periodic:"주기 가설 대조",original:"조건 검산",reconstructed:"복원한 조건 대조",induced:"후보식 대조",rejected:"재사용 기각 후 다시 계산"};
  title.textContent=batch.results.map(r=>r.x.join(", ")+" → "+num(r.value)+unit+" · "+verbs[r.method]).join("\n");
}
function setupSeries(record){
  const {names,x}=record.plan;
  get("changes").placeholder=x.join(", ");
  get("seriesHelp").textContent=names.join(", ")+" 순으로 정수를 적어 주세요. 원래 조건으로 검산한 비교 결과도 검증서에 저장됩니다.";
  get("changes").value=record.variations?.raw||"";
  get("comparison").textContent="";
  get("series").open=!!record.variations;
  if(record.variations)showSeries(record.variations);
}
get("changes").addEventListener("input",()=>{
  if(snapshot)delete snapshot.variations;
  revision++;
  get("comparison").textContent="";
  get("notice").textContent="";
});
get("compare").onclick=()=>{
  if(!snapshot)return;
  try{
    const batch=trySeries(snapshot,get("changes").value);
    snapshot.variations=batch;
    showSeries(batch);
  }catch(err){
    delete snapshot.variations;
    get("comparison").textContent=err.message||"입력을 확인하세요.";
  }
};
function recheck(raw){
  if(typeof raw!=="string"||raw.length>2000000)throw Error();
  const d=JSON.parse(raw);
  if(!d||!["AX ZERO 1.0","AX ZERO 1.1","AX ZERO 1.1.1","AX ZERO 1.2"].includes(d.version)||typeof d.input!=="string"||d.input.includes("\r")||
     !Array.isArray(d.claims)||d.claims.length>8||d.claims.some(n=>!Number.isSafeInteger(n)||n<0||n>8e12)||
     !Array.isArray(d.sources)||d.sources.length>6||d.sources.some(s=>typeof s!=="string"||s.length>1024||/[\r\n]/.test(s)||!s.length)||
     (d.sources.length&&!d.lab))throw Error();
  const legacy=d.version!=="AX ZERO 1.2";
  const out=makeRecord(d.input,d.claims,d.sources,!!d.lab,legacy);
  if(out.status!=="SOLVED")throw Error();
  if(d.variations)out.variations=trySeries(out,d.variations.raw,legacy);
  if(d.version==="AX ZERO 1.0"&&out.plan.op&&AX_DATA.rules[out.plan.op]?.process)throw Error();
  // Check the exact historical shape before recomputing all current probes.
  const expected={...out,version:d.version};
  const seq=out.lab?.sequence;
  if(d.version==="AX ZERO 1.1"&&seq?.status==="rejected"&&
     (seq.predicted<0||seq.predicted>1e12)){
    expected.lab={...out.lab,sequence:{...seq,predicted:null}};
  }
  if(!same(expected,d))throw Error();
  if(!legacy)return out;
  const current=makeRecord(d.input,d.claims,d.sources,!!d.lab);
  if(current.status!=="SOLVED"||current.value!==out.value)throw Error();
  if(d.variations){
    current.variations=trySeries(current,d.variations.raw);
    if(!same(current.variations.results.map(r=>r.value),out.variations.results.map(r=>r.value)))throw Error();
  }
  return current;
}
function putRecord(out){
  get("problem").value=out.plan.op||"";
  get("q").value=out.input;
  get("guess").value=out.claims.join(", ");
  get("formula").value=out.sources.join("\n");
  get("labControls").open=!!out.lab;
  clearResult();
  render(out,out.claims);
}
get("restore").onclick=()=>get("upload").click();
get("upload").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";
  if(!file)return;
  const active=revision;
  try{
    if(file.size>2000000)throw Error();
    const raw=await file.text();
    if(active!==revision)return;
    const checked=recheck(raw);
    putRecord(checked);
    get("loadStatus").textContent="검증서의 입력으로 다시 계산한 결과가 일치합니다.";
  }catch(_){
    if(active===revision)get("loadStatus").textContent="파일이 손상되었거나 계산이 일치하지 않습니다. 현재 내용은 그대로 두었습니다.";
  }
};
get("demo").onclick=()=>{
  get("problem").value="";
  get("q").value=AX_DATA.examples[0];
  get("guess").value="";
  get("labControls").open=true;
  get("formula").value="sum([min(a,b),(a+b)//2])\na+b\n2*min(a,b)";
  clearResult();calculate(true);
};
get("replay").onclick=()=>{
  get("problem").value="";
  get("q").value=AX_DATA.replay.question;
  get("guess").value="";
  get("labControls").open=true;
  get("formula").value=AX_DATA.replay.sources.join("\n");
  clearResult();calculate(true);
};
for(const key of ["flow","wait","shift","pages","tank","dial","play","stairs","growth","boxes","empty","extra","posts","cycles","both","either","exclusive"]){
  const rule=AX_DATA.rules[key];
  const item=node("option",rule.title);item.value=key;get("problem").append(item);
}
get("problem").onchange=()=>{
  const key=get("problem").value;
  if(!key)return;
  get("q").value=AX_DATA.rules[key].example;
  get("guess").value=get("formula").value="";
  get("labControls").open=true;
  clearResult();calculate();
};
get("q").addEventListener("input",()=>get("problem").value="");
sample(0);
