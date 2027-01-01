"use strict";
const ax=createZero(AX_DATA);
const get=id=>document.getElementById(id);
const node=(tag,text="")=>{const el=document.createElement(tag);el.textContent=text;return el};
const num=n=>n.toLocaleString("ko-KR");
const words=(row,plan)=>row.map((v,i)=>v?plan.names[i]+" "+num(v)+(plan.units[i]||"개"):"").filter(Boolean).join(", ")||"없음";
let snapshot=null, display="";
function hide(isHold,message){
  snapshot=null;display="";
  get("hero").className=isHold?"hero hold":"hero wait";
  get("heading").textContent=isHold?"계산 보류":"재고 계산";
  get("badge").textContent=isHold?"입력 확인":"계산 전";
  get("amount").textContent="—";
  get("unit").textContent="";
  get("reason").textContent=message;
  get("detail").hidden=true;
  for(const k of ["notice","printq","rows","claim","split","requirements"])get(k).replaceChildren();
}
function clearResult(){
  hide(false,"조건을 입력한 뒤 계산하고 검증하기를 눌러 주세요.");
  for (const b of document.querySelectorAll("[data-n]"))b.setAttribute("aria-pressed",String(get("q").value===AX_DATA.examples[+b.dataset.n]));
}
function render(out,claims){
  const q=get("q").value;
  const {plan,value:k,allocation,proof:p,left}=out;
  get("printq").textContent=q;
  get("hero").className="hero";
  get("heading").textContent="최대 제작 수량";
  get("amount").textContent=num(k);
  get("amount").className=k>999999?"long":"";
  get("unit").textContent="세트";
  get("badge").textContent="배분 검산 완료";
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
  if(plan.slots){
    const names=p.ids.map(i=>plan.names[i]).join(" + ");
    get("reason").append(node("b",num(k+1)+"세트"),"에 필요한 "+names+"의 합계는 "+num(p.required)+"입니다. 재고가 "+num(p.have)+"이므로 ",node("b",num(p.required-p.have)+"만큼 부족"),"합니다.");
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
  plan.names.forEach((name,i)=>{
    const have=plan.x[i],used=have-left[i];
    const row=node("tr"),title=node("td",name+(plan.units[i]?" ("+plan.units[i]+")":""));
    const rail=node("div"),fill=node("span");rail.className="rail";
    fill.style.width=(have?100*used/have:0)+"%";rail.append(fill);title.append(rail);
    row.append(title,node("td",num(have)),node("td",num(used)),node("td",num(left[i])));
    get("rows").append(row);
    summary.push(name+" · 재고 "+num(have)+" / 사용 "+num(used)+" / 남음 "+num(left[i]));
  });
  get("split").textContent="전체 배분 내역\n"+text.join("\n");
  get("claim").hidden=!claims.length;
  const note=claims.map(v=>num(v)+"세트 예상 → "+(v===k?"일치":v>k?"재고 부족":"최대 "+num(k-v)+"세트 더 가능")).join(" · ");
  get("claim").textContent=note;
  snapshot={version:"AX ZERO 1.0",input:q,claims,...out};
  display=[q,"최대 "+num(k)+"세트",note,get("reason").textContent,...lines,...summary,get("split").textContent].filter(Boolean).join("\n");
}
function calculate(user=false){
  const raw=get("guess").value.trim();
  const claims=raw?raw.split(",").map(x=>x.trim()):[];
  if(claims.length>8||claims.some(s=>!/^[0-9]{1,13}$/.test(s)||+s>8e12)){
    hide(true,AX_DATA.reasons.proposal);
  }else{
    const out=ax.answer(get("q").value);
    if(out.status==="SOLVED")render(out,claims.map(Number));
    else hide(true,out.message);
  }
  if(user&&matchMedia("(max-width:830px)").matches)get("result").scrollIntoView({block:"start"});
}
function sample(i){
  get("q").value=AX_DATA.examples[i];get("guess").value="";clearResult();calculate();
}
for(const b of document.querySelectorAll("[data-n]"))b.addEventListener("click",()=>sample(+b.dataset.n));
get("q").addEventListener("input",clearResult);
get("guess").addEventListener("input",clearResult);
get("clear").onclick=()=>{get("q").value=get("guess").value="";clearResult();get("q").focus()};
get("go").onclick=()=>calculate(true);
document.addEventListener("keydown",e=>{
  if(e.key==="Enter"&&(e.ctrlKey||e.metaKey||e.target===get("guess"))){
    e.preventDefault();calculate(true);
  }
});
get("copy").onclick=async()=>{
  if(!snapshot)return;
  const value=display;
  try {
    await navigator.clipboard.writeText(value);
    if(value===display)get("notice").textContent="결과를 복사했습니다.";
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
sample(0);
