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
  const buttons=[],answersAdded=[];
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
    $("wBody").hidden=true;$("wRecordTable").hidden=false;
    $("wData").rows=6;$("wData").placeholder="이름,방문,유형\n단비,3회,일반\n미루,1회,특별";
    $("wSave").hidden=false;$("wCopy").hidden=false;$("wAmount").className="";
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
      $("wSource").append("Qwen3-4B가 앞선 실험에서 만든 초안을 재생합니다. 모델을 새로 호출하지 않아요.",cancel);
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
      if(trial)box.append(make("p",replay(state().question).note));
      box.append(make("p","입력 자료의 결과  "+fmt(draft.value)+" → "+fmt(result.value)));
    }else if(audit.decision==="consistent"){
      box.append(make("strong",old+"과 검산 결과가 일치합니다."),make("p","두 해석의 비교에 사용한 가상 기록은 "+fmt(audit.compared)+"개입니다."));
    }else if(audit.decision!=="absent"){
      box.append(make("p","이전 규칙을 충분히 검증할 수 없어 새로 적은 조건으로만 계산했어요."));
    }
  }
  function choiceButtons(box,r){
    const a=r.audit;
    if(a.ask){
      const options=make("div","","w-options");
      for(const row of a.ask){
        const order=r.kind==="order";
        const last=(order?row.first:row.slot).at(-1),particle=/[가-힣]/.test(last)&&(last.charCodeAt(0)-44032)%28?"이":"가";
        const clause=order?row.first+particle+" "+row.second+"보다 먼저야.":row.slot+particle+" "+row.item+" 담당"+(row.accept?"이야.":"이 아니야.");
        const question=$("wQuestion").value.trim();
        const joined=question+(/[.?!;]$/.test(question)?" ":". ")+clause;
        const choose=make("button",(order?row.first+" 먼저":row.accept?"연결함":"연결하지 않음")+" · "+fmt(row.remaining)+"가지");
        choose.type="button";choose.title=clause;
        choose.disabled=r.facts.length>=18||joined.length>800;
        choose.onclick=()=>{
          const previous=state();
          const fresh=compute({...previous,question:joined});
          if(!fresh.result.audit||fresh.result.audit.remaining!==row.remaining||
             !engine.same(fresh.result.items,r.items)||!engine.same(fresh.result.slots,r.slots)||!engine.same(fresh.result.facts.slice(0,-1),r.facts)){
            $("wNotice").textContent="조건을 추가한 결과가 예상과 달라서 원래 질문을 유지했습니다.";
            return;
          }
          answersAdded.push(previous.question);
          $("wQuestion").value=joined;
          buttons.forEach(b=>b.setAttribute("aria-pressed","false"));
          reset();render(fresh);$("wResult").focus();
        };
        options.append(choose);
      }
      box.append(options);
      if([...options.children].some(v=>v.disabled))box.append(make("p","입력 길이나 조건 수가 한도에 이르렀습니다. 문장을 줄인 뒤 다시 시도하세요."));
    }
    if(answersAdded.length){
      const undo=make("button","마지막 조건 취소","subtle");
      undo.id="wUndo";undo.type="button";
      undo.onclick=()=>{
        $("wQuestion").value=answersAdded.pop();
        calculate();$("wResult").focus();
      };
      box.append(make("p","직접 추가한 조건 "+answersAdded.length+"개"),undo);
    }
  }
  function renderMatch(payload){
    const r=payload.result,a=r.audit,ok=r.status==="SOLVED";
    const pairs=order=>r.slots.map((name,i)=>name+" → "+order[i]).join(" · ");
    trace=payload;
    $("wBody").hidden=false;$("wRecordTable").hidden=true;
    $("wData").rows=2;$("wData").placeholder="이 문제는 질문만으로 검산합니다.";
    $("wHero").className=ok?"hero":"hero hold";
    $("wTitle").textContent=ok?"조건을 만족하는 배정안":"판단 보류";
    $("wBadge").textContent=ok?"일대일 검산 완료":a.remaining?"조건 부족":"조건 충돌";
    $("wAmount").className="w-order";
    $("wAmount").textContent=ok?fmt(r.slots.length)+"쌍 모두 확인":a.remaining?fmt(a.remaining)+"가지가 가능합니다":"가능한 배정이 없습니다";
    $("wUnit").textContent="";
    $("wWhy").textContent=fmt(a.checks)+"개 배정안과 연결 가능한 짝을 각각 검산했습니다.";
    $("wSave").hidden=!ok;$("wCopy").hidden=!ok;$("wQuoted").textContent=r.question;
    const groups=$("wGroups");
    groups.replaceChildren();
    if(ok){
      groups.append(make("h3",r.roles[0]+" → "+r.roles[1]));
      for(const k of r.slots){
        const row=make("div","","record");
        row.append(make("span",k),make("strong",r.value[k]));groups.append(row);
      }
    }
    const terms=$("wConditions");
    terms.replaceChildren(make("h3","원문에서 찾은 조건"));
    r.facts.forEach((f,i)=>{
      const line=make("div","","w-rule");
      const phrase=make("span",f.subject+" · "+f.choices.join(" 또는 "));
      phrase.append(make("small","‘"+f.source+"’"));
      line.append(make("b",(i+1)+" · "+(f.op==="yes"?"허용":"제외"),f.op==="no"?"w-out":""),phrase);
      terms.append(line);
    });
    const box=$("wEvidence");box.replaceChildren();
    if(a.decision==="refuted"){
      const s=a.steps[0];
      box.append(make("strong",trial?"4B 배정 초안에서 반례를 찾았습니다":"배정 초안에서 반례를 찾았습니다"),
        make("div",pairs(a.proposal),"w-example"),
        make("p",s.clause+"번 조건 ‘"+r.facts[s.clause-1].source+"’에 어긋납니다."));
    }else if(a.decision==="consistent")box.append(make("strong","제안한 배정이 모든 조건과 일치합니다."));
    else if(a.decision==="invalid")box.append(make("p","비교할 배정에 누락, 중복 또는 이름 오류가 있어 원문으로만 검산했어요."));
    else if(a.decision==="not_unique")box.append(make("p","제안한 배정도 가능하지만 다른 답도 있어요."));
    if(a.graph.deficit){
      const shortage=a.graph.deficit;
      box.append(make("strong","서로 다른 짝이 부족합니다"),
        make("p",shortage.slots.join(", ")+" ("+shortage.slots.length+"개)"),
        make("p","연결 가능한 항목 · "+(shortage.choices.join(", ")||"없음")+" ("+shortage.choices.length+"개)"));
      for(const j of a.conflict)box.append(make("p","충돌 "+j+" · "+r.facts[j-1].source));
    }
    if(a.ask){
      box.append(make("strong","두 가지 예를 비교해 보세요."));
      for(const x of a.examples)box.append(make("p",pairs(x),"w-sequence"));
      const question=a.ask[0];
      box.append(make("p","‘"+question.slot+"’와 ‘"+question.item+"’을 연결할까요? 실제로 아는 조건만 추가하세요."));
    }
    choiceButtons(box,r);
    $("wTrace").textContent="배정을 좁힌 과정 · 반례 "+a.steps.length+"개";
    const details=$("wDetail");details.replaceChildren();
    for(const x of a.steps){
      details.append(make("p",pairs(x.order),"w-sequence"),
          make("p",x.clause+"번 조건 위반 · 이 조건까지 적용하면 "+fmt(x.left)+"가지가 남습니다."));
    }
    details.append(make("p","각 항목을 한 번만 사용해 짝을 짓는 경우를 따로 세었습니다. 검토용 결과로, 실제 배정하거나 외부로 보내지 않습니다."));
  }
  function renderOrder(payload){
    const r=payload.result,a=r.audit,ok=r.status==="SOLVED";
    const seq=v=>v.join(" → ");
    trace=payload;
    $("wBody").hidden=false;$("wRecordTable").hidden=true;
    $("wData").rows=2;$("wData").placeholder="이 문제는 질문만으로 검산합니다.";
    $("wHero").className=ok?"hero":"hero hold";
    $("wTitle").textContent=ok?"조건이 맞는 작업 순서":"판단 보류";
    $("wBadge").textContent=ok?"유일한 순서":a.remaining?"조건 부족":"조건 충돌";
    $("wAmount").className="w-order";
    $("wAmount").textContent=ok?seq(r.value):a.remaining?fmt(a.remaining)+"가지가 가능합니다":"모든 조건을 지킬 수 없어요";
    $("wUnit").textContent="";
    $("wWhy").textContent="작업 "+r.items.length+"개 · 전체 순서 "+fmt(a.checks)+"개 전수 검산";
    $("wSave").hidden=!ok;$("wCopy").hidden=!ok;
    $("wQuoted").textContent=r.question;
    const terms=$("wConditions");
    terms.replaceChildren(make("h3","원문에서 찾은 조건"));
    terms.append(make("p",(r.declared?"주어진 작업":"문장에서 찾은 작업")+" · "+fmt(r.items),"caption"));
    r.facts.forEach((f,i)=>{
      const line=make("div","","w-rule");
      const pair=f.names.join(["before","next"].includes(f.op)?" → ":" · ");
      const phrase=make("span",pair);
      phrase.append(make("small","‘"+f.source+"’"));
      line.append(make("b",(i+1)+" · "+data.sequence.labels[f.op],a.conflict.includes(i+1)?"w-out":""),phrase);
      terms.append(line);
    });
    const box=$("wEvidence");box.replaceChildren();
    if(a.decision==="refuted"){
      const hit=a.steps[0];
      box.append(make("strong",trial?"4B가 제시한 순서에서 반례를 찾았습니다":"비교한 순서에서 반례를 찾았습니다"),
        make("div",seq(a.proposal),"w-example"),
        make("p",hit.clause+"번 조건 ‘"+r.facts[hit.clause-1].source+"’에 어긋납니다."));
      if(trial)box.append(make("p",replay(state().question).note));
    }else if(a.decision==="consistent")box.append(make("strong","제안한 순서가 모든 조건과 일치합니다."));
    else if(a.decision==="invalid")box.append(make("p","비교할 순서가 올바르지 않아 원래 조건만 검산했습니다. 모든 작업을 한 번씩 적어 주세요."));
    else if(a.decision==="not_unique")box.append(make("p","제안한 순서도 가능하지만 다른 답도 있어요."));
    if(!ok&&a.remaining){
      box.append(make("strong","두 가지 예를 비교해 보세요."));
      for(const v of a.examples)box.append(make("p",seq(v),"w-sequence"));
      const [m,n]=a.ask;
      box.append(make("p","‘"+m.first+"’, ‘"+n.first+"’ 중 어느 쪽이 먼저인가요?"));
      box.append(make("p","어느 쪽을 골라도 남는 경우가 적도록 두 작업을 골랐습니다. 실제로 아는 조건만 추가하세요."));
    }
    choiceButtons(box,r);
    if(!a.remaining){
      box.append(make("strong","함께 지킬 수 없는 조건"));
      for(const j of a.conflict)box.append(make("p",j+". "+r.facts[j-1].source));
      box.append(make("p","이 조건들 중 한 가지 이상을 바꿔야 합니다. 다른 충돌이 남을 수도 있습니다."));
    }
    $("wTrace").textContent="순서를 좁힌 과정 · 반례 "+a.steps.length+"개";
    const details=$("wDetail");details.replaceChildren();
    for(const x of a.steps){
      details.append(make("p",seq(x.order),"w-sequence"));
      details.append(make("p",x.clause+"번 조건 위반 · 이 조건까지 적용하면 "+fmt(x.left)+"가지가 남습니다."));
    }
    details.append(make("p","마지막으로 처음의 "+fmt(a.checks)+"가지 순서를 모든 조건에 다시 대조했습니다. 실제 작업은 실행하지 않습니다."));
  }
  const policyLabel=v=>({YES:"예",NO:"아니요",UNKNOWN:"근거 부족",CONFLICT:"조건 충돌"})[v];
  function policyFact(atom,yes){
    if(atom.endsWith(" 있다"))return atom.slice(0,-2)+(yes?"있다":"없다");
    if(atom.endsWith(" 가능하다"))return atom.slice(0,-4)+(yes?"가능하다":"불가능하다");
    const root=atom.slice(0,-1);
    if(atom.endsWith("이다")){
      if(yes)return atom;
      const word=atom.slice(0,-2),code=word.at(-1).charCodeAt(0);
      return word+(code>=44032&&code<=55203&&(code-44032)%28?"이":"가")+" 아니다";
    }
    if(!yes)return root+"지 않는다";
    if(atom.endsWith("하다"))return atom;
    if(atom.endsWith("되다"))return atom.slice(0,-2)+"된다";
    const c=root.charCodeAt(root.length-1);
    if(c>=44032&&c<=55203&&(c-44032)%28===0)return root.slice(0,-1)+String.fromCharCode(c+4)+"다";
    return root+"는다";
  }
  function policyChoice(box,r){
    const pair=r.audit.clarify;
    if(pair){
      const base=r.atoms[pair[0].literal-1];
      box.append(make("strong","추가로 확인할 사실"),make("p","‘"+base+"’가 맞나요? 아는 사실만 추가하세요."));
      if(trial){
        box.append(make("p","새 사실을 넣으려면 먼저 초안 비교를 끄세요."));
      }else{
        const options=make("div","","w-options");
        for(const row of pair){
          const sentence=policyFact(base,row.literal>0)+". ";
          const joined=r.question.slice(0,-r.ask.length)+sentence+r.ask;
          const button=make("button",row.literal>0?"맞아요":"아니에요");
          button.title=sentence.trim();
          button.type="button";
          button.disabled=joined.length>800||r.facts.length>=16;
          button.onclick=()=>{
            const previous=state();
            const fresh=compute({...previous,question:joined});
            const next=fresh.result,a=next.audit;
            if(next.kind!=="policy"||!a||a.yes!==row.yes||a.no!==row.no||
               !engine.same(r.atoms,next.atoms)||r.query!==next.query||
               !engine.same(next.facts.slice(0,-1),r.facts)||next.facts.at(-1).head!==row.literal||
               next.facts.at(-1).terms.length){
              $("wNotice").textContent="새 조건을 원문과 대조할 수 없어 원래 질문을 유지했습니다.";
              return;
            }
            answersAdded.push(previous.question);
            $("wQuestion").value=joined;
            buttons.forEach(b=>b.setAttribute("aria-pressed","false"));
            reset();render(fresh);$("wResult").focus();
          };
          options.append(button);
        }
        box.append(options);
        if([...options.children].some(b=>b.disabled))box.append(make("p","길이나 조건 수가 한도에 이르렀어요. 문장을 줄인 뒤 다시 시도하세요."));
      }
    }
    choiceButtons(box,r);
  }
  function renderPolicy(payload){
    const r=payload.result,a=r.audit,ok=r.status==="SOLVED";
    const caption=lit=>r.atoms[Math.abs(lit)-1]+(lit>0?"":" [거짓]");
    const example=w=>w.map(i=>r.atoms[Math.abs(i)-1]+" · "+(i>0?"참":"거짓")).join("\n");
    trace=payload;
    $("wBody").hidden=false;$("wRecordTable").hidden=true;
    $("wData").rows=2;$("wData").placeholder="규칙과 사실, 질문을 위에 함께 적으세요.";
    $("wHero").className=ok?"hero":"hero hold";
    $("wTitle").textContent=r.ask;
    $("wBadge").textContent=ok?"조건 검산 완료":"판단 보류";
    $("wAmount").className="w-order";
    $("wAmount").textContent=policyLabel(a.verdict);
    $("wUnit").textContent="";
    $("wWhy").textContent="조건을 지키는 경우 "+fmt(a.remaining)+"가지 · 예 "+fmt(a.yes)+"가지 · 아니요 "+fmt(a.no)+"가지";
    $("wSave").hidden=!ok;$("wCopy").hidden=!ok;$("wQuoted").textContent=r.question;
    const groups=$("wGroups");groups.replaceChildren();
    const terms=$("wConditions");terms.replaceChildren(make("h3",!a.remaining?"함께 지킬 수 없는 조건":ok?"결론을 정하는 근거":"조건과 사실"));
    const line=(f,i)=>{
      const row=make("div","","w-rule");
      const text=f.terms.length?f.terms.map(caption).join(f.join==="all"?" 그리고 ":" 또는 ")+" → "+caption(f.head):caption(f.head);
      const phrase=make("span",text);
      phrase.append(make("small","‘"+f.source+"’"));
      row.append(make("b",(i+1)+" · "+(f.terms.length?"규칙":"사실")),phrase);
      return row;
    };
    r.facts.forEach((f,i)=>{if(!a.core.length||a.core.includes(i+1))terms.append(line(f,i))});
    const box=$("wEvidence");box.replaceChildren();
    if(a.counterexample){
      box.append(make("strong",(trial?"4B의 ":"")+"초안 ‘"+policyLabel(a.proposal)+"’에 대한 반례"),
        make("p","다음 경우는 원문의 조건을 모두 지켜요."),make("div",example(a.counterexample),"w-example w-world"));
    }else if(a.decision==="disproved_by_exhaustion"){
      box.append(make("strong","초안과 다른 결론입니다"),make("p","모든 경우를 검사해 ‘"+policyLabel(a.proposal)+"’를 기각했습니다."));
    }else if(a.decision==="consistent"){
      box.append(make("strong","초안과 검산 결과가 일치합니다."));
    }else if(a.decision==="invalid"){
      box.append(make("p","초안 형식이 맞지 않아 원문만 검산했습니다."));
    }
    if(!ok){
      box.append(make("p",r.message));
      for(const w of a.examples){
        if(engine.same(w,a.counterexample))continue;
        box.append(make("strong",w.includes(r.query)?"‘예’가 되는 경우":"‘아니요’가 되는 경우"),make("div",example(w),"w-example w-world"));
      }
    }else if(!a.counterexample){
      box.append(make("strong","모든 조건을 만족하는 한 가지 예"),make("div",example(a.examples[0]),"w-example w-world"));
    }
    if(trial)box.append(make("p",replay(state().question).note));
    policyChoice(box,r);
    $("wTrace").textContent=fmt(a.checks)+"가지 가정 검산 · 조건을 좁힌 과정";
    const details=$("wDetail");details.replaceChildren();
    details.append(make("p","원문 전체를 확인한 뒤, 각 규칙을 논리식으로 바꿔 다시 검사했습니다. 경우의 수는 확률이 아닙니다."));
    for(const [i,f] of r.facts.entries()){
      if(a.core.length&&!a.core.includes(i+1))details.append(make("p",(i+1)+"번은 위 근거에서 생략해도 결론이 같습니다."),line(f,i));
    }
    for(const step of a.steps){
      details.append(make("p",step.clause+"번을 위반한 예 · 이 조건까지 적용하면 "+fmt(step.left)+"가지가 남습니다."),
        make("div",example(step.world),"w-example w-world"));
    }
    if(a.necessary.length){
      details.append(make("h3","표시한 근거에서 한 문장씩 뺀다면"));
      for(const test of a.necessary){
        details.append(make("p",test.clause+"번을 빼면 "+(ok?"반대 결론도 가능해요.":"이런 경우가 남아요.")),
          make("div",example(test.world),"w-example w-world"));
      }
    }
  }
  function render(payload){
    if(payload.result.kind==="policy")return renderPolicy(payload);
    if(payload.result.kind==="match")return renderMatch(payload);
    if(payload.result.kind==="order")return renderOrder(payload);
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
    if(g.reworded)terms.append(make("p","검산에 사용한 문장 · "+g.reworded,"caption"));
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
    }else if(engine.isMatch(s.question,s.records)){
      if(s.previous.trim()){
        try{draft=engine.matchProposal(s.previous)}
        catch(_){return {result:{status:"HOLD",message:data.matching.reasons.candidate}};}
      }
    }else if(engine.isOrder(s.question,s.records)){
      if(s.previous.trim())draft={order:s.previous.replaceAll("→",",").split(",").map(v=>v.trim())};
    }else if(engine.isPolicy(s.question,s.records)){
      if(s.previous.trim()){
        const key=s.previous.trim().toUpperCase();
        if(!["예","네","아니요","아니오","YES","NO"].includes(key))return {result:{status:"HOLD",message:data.policy.reasons.candidate}};
        draft={verdict:["예","네","YES"].includes(key)?"YES":"NO"};
      }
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
      if(answer.result.status==="SOLVED"||["order","match","policy"].includes(answer.result.kind)&&answer.result.audit)render(answer);
      else reset(answer.result.message);
    }catch(_){reset("계산을 검증할 수 없습니다. 입력을 확인하세요.")}
    if(focus&&matchMedia("(max-width:830px)").matches)$("wResult").focus();
  }
  function put(input){
    answersAdded.length=0;
    $("wQuestion").value=input.question;$("wData").value=input.records;
    $("wPrevious").value=input.previous;
    $("wPrior").open=!!input.previous;chooseSource(input.trial);
    $("wMore").open=samples.some((s,i)=>i>=6&&![11,14,18].includes(i)&&s.question===input.question);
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
    $(i<6?"wExamples":[11,14,18].includes(i)?"wDirect":"wExtra").append(b);
  });
  $("wRun").onclick=()=>calculate(true);
  $("wClear").onclick=()=>{put({question:"",records:"",previous:"",trial:false});reset();$("wQuestion").focus()};
  $("wFilter").onclick=()=>{if(trace&&trace.rows){filter=!filter;renderRows()}};
  for(const id of ["wQuestion","wData","wPrevious"]){
    $(id).addEventListener("input",()=>{
      answersAdded.length=0;
      if(trial&&(id!=="wData"||!samples.find(x=>x.question===$("wQuestion").value)?.records))chooseSource(false);
      for(const b of buttons)b.setAttribute("aria-pressed","false");
      reset("입력이 바뀌었습니다. 조건을 다시 검산해 주세요.",true);
    });
    $(id).addEventListener("keydown",e=>{
      if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();calculate(true)}
    });
  }
  $("wSave").onclick=()=>{
    if(!trace||trace.result.status!=="SOLVED")return;
    const payload={version:data.version,input:state(),result:trace.result};
    const body=JSON.stringify(payload,null,2);
    const url=URL.createObjectURL(new Blob([body],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download=trace.result.kind==="policy"?"AX-ZERO-policy.json":trace.result.kind==="order"?"AX-ZERO-order.json":trace.result.kind==="match"?"AX-ZERO-match.json":"AX-ZERO-work.json";document.body.append(a);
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
    if(!trace||trace.result.status!=="SOLVED")return;
    const r=trace.result;
    const suffix=r.guide?.plan?.op==="group"?"":$("wUnit").textContent;
    const lines=r.kind==="policy"?[r.question,"결론 · "+policyLabel(r.value),"검산 · "+fmt(r.audit.checks)+"가지 중 "+fmt(r.audit.remaining)+"가지가 조건과 일치",...r.audit.core.map(n=>r.facts[n-1].source)]:r.kind==="match"?[r.question,...r.slots.map(k=>k+" → "+r.value[k]),"검산 · "+r.audit.checks+"개 중 1개",...r.facts.map(f=>f.source)]:r.kind==="order"?[r.question,"순서 · "+r.value.join(" → "),"검산 · "+r.audit.checks+"개 중 1개",...r.facts.map(f=>f.source)]:[r.question,$("wTitle").textContent+" · "+fmt(r.value)+suffix,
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
