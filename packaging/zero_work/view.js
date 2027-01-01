(function workPage(data,samples){
  "use strict";
  const engine=createWork(data),$=id=>document.getElementById(id);
  const make=(name,text,cl="")=>{
    const n=document.createElement(name);n.textContent=text;if(cl)n.className=cl;return n;
  };
  const fmt=n=>n==null?"없음":typeof n==="boolean"?(n?"포함":"제외"):
    Array.isArray(n)?(n.map(fmt).join(", ")||"없음"):typeof n==="object"?
      (Object.entries(n).map(([k,v])=>k+" "+fmt(v)).join(", ")||"없음"):typeof n==="number"?n.toLocaleString("ko-KR"):String(n);
  const replay=q=>samples.find(s=>s.trial&&s.question===q)?.trial;
  const buttons=[];
  const describe=(row,schema)=>Object.entries(row).map(([k,v])=>k+" "+fmt(v)+(schema[k]?.unit||"")).join(" · ");
  let trace=null,revision=0,filter=false,trial=false;
  const nav=useWork=>{
    $("workMain").hidden=!useWork;$("classic").hidden=useWork;
    $("workTab").setAttribute("aria-pressed",String(useWork));
    $("classicTab").setAttribute("aria-pressed",String(!useWork));
  };
  $("workTab").onclick=()=>nav(true);
  $("classicTab").onclick=()=>nav(false);
  function reset(message="",pending=false){
    trace=null;revision++;filter=false;
    $("wBody").hidden=true;
    $("wHero").className=message&&!pending?"hero hold":"hero wait";
    $("wTitle").textContent=message&&!pending?"판단 보류":"업무 결과";
    $("wBadge").textContent=message&&!pending?"입력 확인":"계산 전";
    $("wAmount").textContent="—";$("wUnit").textContent="";
    $("wWhy").textContent=message||"업무와 자료를 넣고 조건을 검산해 주세요.";
    $("wRows").tHead.replaceChildren();$("wRows").tBodies[0].replaceChildren();
    for(const id of ["wEvidence","wGroups","wQuoted","wConditions","wDetail","wTrace","wLoad","wNotice"])$(id).replaceChildren();
    $("wPath").open=false;
  }
  function chooseSource(on){
    trial=on;
    $("wSource").replaceChildren();$("wSource").hidden=!on;
    $("wPrior").hidden=on;
    if(on){
      const cancel=make("button","비교 끄기","subtle");
      cancel.onclick=()=>{chooseSource(false);reset();calculate()};
      $("wSource").append("Qwen3-4B가 앞선 실험에서 만든 조건을 재생합니다. 모델을 새로 호출하지 않아요.",cancel);
    }
  }
  function renderRows(){
    const {rows,result}=trace;
    const table=$("wRows"),names=Object.keys(result.schema),h=document.createElement("tr");
    for(const t of ["행",...names.map(k=>k+(result.schema[k].unit?" ("+result.schema[k].unit+")":"")),"판정"])
      h.append(make("th",t));
    table.tHead.replaceChildren(h);table.tBodies[0].replaceChildren();
    const selected=new Set(result.selected);
    rows.forEach((row,i)=>{
      const match=selected.has(i+1);
      if(filter&&!match)return;
      const tr=document.createElement("tr");
      if(!match)tr.className="skip";
      tr.append(make("td",String(i+1)));
      for(const name of names)tr.append(make("td",fmt(row[name])));
      const p=result.guide.plan;
      let note=match?"선택":engine.reason(result.guide,row).join(" · ")||"제외";
      if(p?.op==="trim"&&!match)note="그룹 "+(p.direction==="max"?"최고":"최저")+" 순위 제외";
      if(p?.op==="scale"&&match&&engine.reason({facts:[p.gate]},row).length===0)
        note=p.n+"배 · "+fmt(row[p.rank]*p.n)+(result.schema[p.rank].unit||"");
      tr.append(make("td",note));
      table.tBodies[0].append(tr);
    });
    $("wFilter").textContent=filter?"전체 행 보기":"선택한 행만";
    $("wFilter").setAttribute("aria-pressed",String(filter));
  }
  function formatFact(f,result){
    const ref=typeof f.value==="string"&&f.value.startsWith("$");
    const unit=ref?"":result.schema[f.field].unit||f.unit||"";
    return f.field+" "+data.ops[f.op]+" "+(ref?f.value.slice(1):fmt(f.value))+unit;
  }
  function renderEvidence(trace){
    const {result,rows}=trace;
    const audit=result.audit,x=audit.counterexample,box=$("wEvidence");
    const old=trial?"4B 초안":"이전 규칙";
    box.replaceChildren();
    if(x){
      const draft=engine.original(audit.proposal,rows);
      box.append(make("strong",old+"의 반례를 찾았습니다"));
      const specimen=x.kind==="selection"?[x.row]:x.rows;
      for(const sample of specimen)box.append(make("div",describe(sample,result.schema),"w-example"));
      box.append(make("p","가상 기록에서 "+old+"은 "+fmt(x.predicted)+", 읽어 낸 조건은 "+fmt(x.required)+"입니다."));
      if(trial)box.append(make("p",replay(result.question).note));
      box.append(make("p","입력 자료의 결과  "+fmt(draft.value)+" → "+fmt(result.value)));
    }else if(audit.decision==="consistent"){
      box.append(make("strong",old+"과 검산 결과가 일치합니다."),make("p","두 해석의 비교에 사용한 가상 기록은 "+fmt(audit.compared)+"개입니다."));
    }else if(audit.decision!=="absent"){
      box.append(make("p","이전 규칙을 충분히 검증할 수 없어 새로 적은 조건으로만 계산했어요."));
    }
  }
  function render(payload){
    const {result}=payload,g=result.guide,a=result.audit,schema=result.schema;
    trace=payload;filter=false;
    const title=g.mode==="list"&&g.target?"목록":data.titles[g.mode];
    $("wBody").hidden=false;$("wHero").className="hero";
    $("wTitle").textContent=(g.target+" "+title).trim();
    $("wBadge").textContent="행별 검산 완료";
    const display=fmt(result.value);
    $("wAmount").className=display.length>9?"w-long":"";
    $("wAmount").textContent=Array.isArray(result.value)&&result.value.length>12?
      fmt(result.value.slice(0,12))+" 외 "+(result.value.length-12)+"건":display;
    $("wUnit").textContent=g.mode==="count"?"건":g.mode==="distinct"?"개":
      ["max","min","sum","median"].includes(g.mode)?schema[g.target].unit:"";
    const grouped=g.plan?.op==="group";
    $("wGroups").replaceChildren();
    if(grouped){
      const suffix=$("wUnit").textContent;
      const pairs=Object.entries(result.value);
      $("wAmount").textContent=fmt(pairs.length);
      $("wUnit").textContent="개 그룹";
      $("wTitle").textContent=g.plan.by+"별 "+$("wTitle").textContent;
      for(const [k,v] of pairs){
        const line=make("div","","record");
        line.append(make("span",k),make("strong",fmt(v)+suffix));$("wGroups").append(line);
      }
    }
    $("wWhy").textContent="전체 "+result.rows+"행 중 "+result.selected.length+"행 선택 · 가상 기록 "+fmt(a.checks)+"개 대조"+
      (a.batch_checks?" · "+a.batch_checks+"묶음 검산":"");
    $("wQuoted").textContent=result.question;
    const terms=$("wConditions");
    terms.replaceChildren(make("h3","원문에서 찾은 조건"));
    for(const term of g.definitions)terms.append(make("p",term.term+" · "+term.meaning,"caption"));
    if(g.plan){
      terms.append(make("p",g.plan.source));
      if(g.plan.op==="trim")terms.append(make("p","그룹별로 "+(g.plan.direction==="min"?"작은":"큰")+" 값부터 "+g.plan.n+"개를 뺍니다. 동점이면 앞 행을 먼저 제외합니다."));
      if(g.plan.op==="scale")terms.append(make("p",formatFact(g.plan.gate,result)+"인 행의 "+g.target+"에 "+g.plan.n+"를 곱하고 남은 값은 그대로 더해요."));
    }
    if(g.mode==="median")terms.append(make("p","정렬 후 가운데 두 값이 남으면 두 값의 평균입니다.","caption"));
    if(g.facts.some(f=>f.complement))terms.append(make("p","두 조건을 모두 만족하는 행을 제외했어요. 아래 조건은 남기는 행의 기준입니다."));
    if(!g.facts.length&&!g.plan)terms.append(make("p","전체 행을 대상으로 합니다."));
    for(const f of g.facts){
      const line=make("div","","w-rule");
      const phrase=make("span",formatFact(f,result));
      phrase.append(make("small","‘"+f.source+(f.negative_source?" … "+f.negative_source:"")+"’"));
      line.append(make("b",data.links[f.group],f.negative?"w-out":""),phrase);terms.append(line);
    }
    renderEvidence(payload);renderRows();
    $("wTrace").textContent="규칙을 만든 과정 · "+a.refinements+"회 보완";
    const details=$("wDetail");details.replaceChildren();
    details.append(make("p","원문에서 찾은 숫자의 앞뒤와 분류 값을 바꿔 가며 가상 기록을 만들었습니다. 조건에서 벗어나는 예를 찾을 때마다 분류 규칙을 다시 만들고, 최종 규칙은 실제 행마다 원문 조건으로 대조했습니다."));
    if(a.steps.length)details.append(make("p","처음 발견한 사례를 최대 네 개까지 보여 줍니다."));
    a.steps.forEach((x,i)=>details.append(make("p",(i+1)+". "+describe(x.row,schema)+"  /  "+fmt(x.predicted)+" → "+fmt(x.required))));
    if(a.compared)details.append(make("p","처음 두 해석을 비교할 때의 검사 공간은 "+fmt(a.compared)+"개 조합입니다."));
  }
  function state(){
    return {question:$("wQuestion").value,records:$("wData").value,previous:$("wPrevious").value,trial};
  }
  function compute(s){
    let draft=null;
    if(s.trial){
      const proposal=replay(s.question);
      if(!proposal||s.previous)throw Error("replay");
      draft=proposal.draft;
    }else if(s.previous.trim()){
      try{
        const records=s.records.trim()?s.records:engine.inputs(s.question,null).rows;
        draft=engine.proposalFromText(s.previous,records);
      }catch(e){return {result:{status:"HOLD",message:"이전 규칙을 읽지 못했습니다. 비교 문장을 확인하거나 비워 주세요."}};}
    }
    return engine.run(s.question,s.records,draft);
  }
  function calculate(focus=false){
    reset();
    try {
      const answer=compute(state());
      if(answer.result.status==="SOLVED")render(answer);
      else reset(answer.result.message);
    }catch(_){reset("계산을 검증할 수 없습니다. 입력을 확인하세요.")}
    if(focus&&matchMedia("(max-width:830px)").matches)$("wResult").focus();
  }
  function put(input){
    $("wQuestion").value=input.question;$("wData").value=input.records;
    $("wPrevious").value=input.previous;
    $("wPrior").open=!!input.previous;chooseSource(input.trial);
    $("wMore").open=samples.slice(6).some(s=>s.question===input.question);
    buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(samples[i].question===input.question&&samples[i].records===input.records)));
  }
  function sample(i){
    const x=samples[i];
    put({question:x.question,records:x.records,previous:x.compare||"",trial:!!x.trial});
    calculate(false);
  }
  samples.forEach((x,i)=>{
    const b=make("button",x.title);
    b.type="button";b.onclick=()=>sample(i);
    buttons.push(b);
    $(i<6?"wExamples":"wExtra").append(b);
  });
  $("wRun").onclick=()=>calculate(true);
  $("wClear").onclick=()=>{put({question:"",records:"",previous:"",trial:false});reset();$("wQuestion").focus()};
  $("wFilter").onclick=()=>{if(trace){filter=!filter;renderRows()}};
  for(const id of ["wQuestion","wData","wPrevious"]){
    $(id).addEventListener("input",()=>{
      if(id!=="wData"&&trial)chooseSource(false);
      for(const b of buttons)b.setAttribute("aria-pressed","false");
      reset("입력이 바뀌었습니다. 조건을 다시 검산해 주세요.",true);
    });
    $(id).addEventListener("keydown",e=>{
      if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();calculate(true)}
    });
  }
  $("wSave").onclick=()=>{
    if(!trace)return;
    const payload={version:data.version,input:state(),result:trace.result};
    const body=JSON.stringify(payload,null,2);
    const url=URL.createObjectURL(new Blob([body],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download="AX-ZERO-work.json";document.body.append(a);
    a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
    $("wNotice").textContent="검증서에 자료가 함께 저장됩니다. 공유하기 전에 내용을 확인하세요.";
  };
  $("wRestore").onclick=()=>$("wUpload").click();
  $("wUpload").onchange=async event=>{
    const file=event.target.files[0];event.target.value="";
    if(!file)return;
    const current=revision;
    try{
      if(file.size>2200000)throw Error();
      const source=await file.text();
      if(current!==revision)return;
      const doc=JSON.parse(source),s=doc.input;
      if(doc.version!==data.version||!engine.same(Object.keys(doc).sort(),["input","result","version"])||
         !engine.same(Object.keys(s).sort(),["previous","question","records","trial"])||
         typeof s.trial!=="boolean"||typeof s.previous!=="string"||typeof s.question!=="string"||
         typeof s.records!=="string"||s.previous.length>800||s.records.length>160000||s.question.length>160000)throw Error();
      const fresh=compute(s);
      if(fresh.result.status!=="SOLVED"||!engine.same(fresh.result,doc.result))throw Error();
      reset();put(s);render(fresh);
      $("wLoad").textContent="원문과 자료로 다시 계산해 검증서와 대조했습니다.";
    }catch(_){
      if(current===revision)$("wLoad").textContent="다른 판본의 검증서이거나 내용이 손상됐습니다. 현재 결과를 유지했습니다.";
    }
  };
  $("wPrint").onclick=()=>{if(trace)window.print()};
  $("wCopy").onclick=async()=>{
    if(!trace)return;
    const r=trace.result;
    const suffix=r.guide.plan?.op==="group"?"":$("wUnit").textContent;
    const lines=[r.question,$("wTitle").textContent+" · "+fmt(r.value)+suffix,
      "선택한 행 · "+fmt(r.selected),...r.guide.facts.map(f=>data.links[f.group]+" · "+formatFact(f,r))];
    const update=revision;
    try{
      await navigator.clipboard.writeText(lines.join("\n"));
      if(update===revision)$("wNotice").textContent="결과와 선택 조건을 복사했습니다.";
    }catch(_){
      if(update!==revision)return;
      const box=make("textarea","");box.value=lines.join("\n");box.readOnly=true;
      box.setAttribute("aria-label","직접 복사할 결과");$("wNotice").replaceChildren(box);box.select();
    }
  };
  sample(0);
})(AX_WORK,WORK_EXAMPLES);
