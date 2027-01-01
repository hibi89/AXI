/* Drive only our temporary cloud-runner Chrome profile on the extracted file.
   No browser dependency or external site. Chromium and Node >=22 must be installed. */
"use strict";
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {spawn}=require("node:child_process");
const assert=require("node:assert/strict");
const [exe,file]=process.argv.slice(2);
const dir=path.dirname(file),profile=path.join(dir,"live-profile");
const downloads=path.join(dir,"download");
fs.mkdirSync(downloads);
const browser=spawn(exe,["--headless","--no-first-run","--no-default-browser-check","--disable-extensions",
  "--disable-sync","--disable-gpu","--disable-background-networking","--remote-debugging-address=127.0.0.1",
  "--remote-debugging-port=0","--user-data-dir="+profile,"about:blank"],{stdio:"ignore",windowsHide:true});
let ws,seq=0;
const pending=new Map(),exceptions=[],contacts=[];
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,label,limit=15000){
  const end=Date.now()+limit;
  while(Date.now()<end){
    const v=await fn();
    if(v)return v;
    await pause(75);
  }
  throw Error("timeout: "+label);
}
function command(method,params={}){
  return new Promise((resolve,reject)=>{
    const id=++seq;
    pending.set(id,{resolve,reject});
    ws.send(JSON.stringify({id,method,params}));
  });
}
async function page(expression){
  const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true,userGesture:true});
  if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
  return r.result.value;
}
async function choose(target,selector="#upload"){
  const {root}=await command("DOM.getDocument");
  const {nodeId}=await command("DOM.querySelector",{nodeId:root.nodeId,selector});
  await command("DOM.setFileInputFiles",{nodeId,files:[target]});
}
async function dimensions(width){
  await command("Emulation.setDeviceMetricsOverride",{width,height:860,deviceScaleFactor:1,mobile:width<=440});
  const result=await page("({width:innerWidth,scroll:document.documentElement.scrollWidth})");
  assert.equal(result.width,width);
  assert.ok(result.scroll<=width,JSON.stringify(result));
}
async function main(){
  const filePort=path.join(profile,"DevToolsActivePort");
  const port=await until(()=>fs.existsSync(filePort)&&Number(fs.readFileSync(filePort,"utf8").split("\n")[0]),"new isolated profile");
  const target=await until(async()=>{
    const tabs=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
    return tabs.find(x=>x.type==="page"&&x.url==="about:blank");
  },"our initial page");
  assert.ok(target.webSocketDebuggerUrl.startsWith("ws://127.0.0.1:"+port+"/"));
  ws=new WebSocket(target.webSocketDebuggerUrl);
  ws.addEventListener("message",event=>{
    const msg=JSON.parse(event.data);
    if(msg.id){
      const cb=pending.get(msg.id);pending.delete(msg.id);
      if(!cb)return;
      if(msg.error)cb.reject(Error(msg.error.message));else cb.resolve(msg.result);
    }else if(msg.method==="Runtime.exceptionThrown")exceptions.push(msg.params.exceptionDetails.text);
    else if(msg.method==="Network.requestWillBeSent"&&/^(http|ws)s?:/i.test(msg.params.request.url))contacts.push(msg.params.request.method);
  });
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
  await command("Page.enable");await command("Runtime.enable");await command("Network.enable");
  await command("Network.emulateNetworkConditions",{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await command("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:downloads});
  await command("Page.navigate",{url:pathToFileURL(file).href});
  await until(()=>page('document.readyState==="complete"&&document.getElementById("amount")?.textContent==="5"'),"original file");
  assert.equal(await page("navigator.onLine"),false);
  const click=id=>page('document.getElementById('+JSON.stringify(id)+').click()');
  const field=(id,what="textContent")=>page('document.getElementById('+JSON.stringify(id)+')['+JSON.stringify(what)+']');
  const widths=[320,390,768,1366];
  const replay=await field("wAmount");
  assert.equal(replay,"75","work example: "+await field("wWhy")+" "+exceptions.join());
  assert.match(await field("wEvidence"),/4B.*반례/);
  assert.equal(await field("wUnit"),"만원");
  for(const w of widths){
    await dimensions(w);
    if(process.argv.includes("--capture")&&[390,1366].includes(w)){
      const shot=await command("Page.captureScreenshot",{format:"png",captureBeyondViewport:true});
      fs.writeFileSync(path.join(dir,"browser-"+w+".png"),Buffer.from(shot.data,"base64"));
    }
  }
  await click("wFilter");
  assert.equal(await page('document.querySelectorAll("#wRows tbody tr").length'),2);
  await click("wSave");
  const workfile=path.join(downloads,"AX-ZERO-work.json");
  await until(()=>fs.existsSync(workfile)&&fs.statSync(workfile).size>20,"work receipt");
  const receipt=JSON.parse(fs.readFileSync(workfile,"utf8"));
  assert.deepEqual(receipt.result.selected,[1,4]);
  assert.equal(receipt.result.audit.decision,"refuted");
  for(const [i,want] of ["75","2","아라, 미루","2,100","1","—"].entries()){
    await page('document.getElementById("wExamples").children['+i+'].click()');
    assert.equal(await field("wAmount"),want,"example "+i+" "+await field("wWhy"));
    await dimensions(320);await dimensions(1366);
  }
  assert.equal(await field("wBody","hidden"),true);
  for(const [i,want] of ["가온, 나래, 바다","2","26","8,700","3"].entries()){
    await page('document.getElementById("wMore").open=true;document.getElementById("wExtra").children['+i+'].click()');
    assert.equal(await field("wAmount"),want,"more "+i+" "+await field("wWhy"));
    if(i===0)assert.match(await field("wEvidence"),/4B.*반례/);
    if(i===1){
      assert.match(await field("wGroups"),/서편10.5분/);
      assert.match(await field("wGroups"),/동편5분/);
    }
    if(i===2)assert.match(await field("wRows"),/순위 제외/);
    if(i===3)assert.match(await field("wRows"),/2배/);
    if(i===4)assert.match(await field("wConditions"),/모두 만족/);
    await dimensions(320);await dimensions(1366);
  }
  const chosen="녹음 → 편집 → 검토 → 전달";
  const orderFile=path.join(downloads,"order-checked.json");
  for(const [i,want] of [chosen,"3가지가 가능합니다","모든 조건을 지킬 수 없어요"].entries()){
    await page(i===0?'document.getElementById("wDirect").children[0].click()':
      'document.getElementById("wMore").open=true;document.getElementById("wExtra").children['+(i+4)+'].click()');
    assert.equal(await field("wAmount"),want,"order "+i+" "+await field("wWhy"));
    assert.equal(await field("wRecordTable","hidden"),true);
    assert.equal(await field("wSave","hidden"),i!==0);
    assert.equal(await field("wCopy","hidden"),i!==0);
    if(!i){
      assert.match(await field("wWhy"),/24개 전수/);
      assert.match(await field("wEvidence"),/반례.*검토는 편집 바로 다음이야/);
      await click("wSave");
      await until(()=>fs.readdirSync(downloads).some(n=>n.endsWith(".json")&&n!=="AX-ZERO-work.json"),"order receipt");
      const savedOrder=fs.readdirSync(downloads).find(n=>n.endsWith(".json")&&n!=="AX-ZERO-work.json");
      assert.equal(JSON.parse(fs.readFileSync(path.join(downloads,savedOrder),"utf8")).result.value.join(" → "),chosen);
      fs.copyFileSync(path.join(downloads,savedOrder),orderFile);
    }
    if(i===1)assert.match(await field("wEvidence"),/두 가지 예.*어느 쪽이 먼저/);
    if(i===1){
      const pick='Array.from(document.querySelectorAll("#wEvidence button")).find(b=>b.textContent.includes("1가지")).click()';
      const text=await field("wQuestion","value");
      assert.equal(await page('document.querySelectorAll(".w-options button").length'),2);
      await page(pick);
      assert.equal(await field("wBadge"),"유일한 순서");
      assert.equal(await field("wSave","hidden"),false);
      assert.ok((await field("wQuestion","value")).length>text.length);
      await click("wUndo");
      assert.equal(await field("wAmount"),want);
      assert.equal(await field("wQuestion","value"),text);
      assert.equal(await field("wSave","hidden"),true);
    }
    if(i===2)assert.match(await field("wEvidence"),/지킬 수 없는 조건.*처음이야/);
    await page('document.getElementById("wPath").open=true');
    for(const w of widths)await dimensions(w);
    if(!i&&process.argv.includes("--capture")){
      const shot=await command("Page.captureScreenshot",{format:"png",captureBeyondViewport:true});
      fs.writeFileSync(path.join(dir,"browser-order.png"),Buffer.from(shot.data,"base64"));
    }
  }
  await choose(orderFile,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("대조")'),"order restore");
  assert.equal(await field("wAmount"),chosen);
  const broker=JSON.parse(fs.readFileSync(orderFile,"utf8"));
  broker.result.audit.steps[0].clause=99;
  const forged=path.join(downloads,"order-fake.json");
  fs.writeFileSync(forged,JSON.stringify(broker),{flag:"wx"});
  await choose(forged,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("손상")'),"order rejection");
  assert.equal(await field("wAmount"),chosen);
  const matchFile=path.join(downloads,"AX-ZERO-match.json");
  await page('document.getElementById("wDirect").children[1].click()');
  assert.equal(await field("wAmount"),"3쌍 모두 확인",await field("wWhy"));
  assert.match(await field("wGroups"),/단비조명솔음향이든진행/);
  assert.match(await field("wEvidence"),/반례.*어긋납니다/);
  assert.equal(await field("wRecordTable","hidden"),true);
  await click("wSave");
  await until(()=>fs.existsSync(matchFile)&&fs.statSync(matchFile).size>10,"save matching");
  const matched=JSON.parse(fs.readFileSync(matchFile,"utf8"));
  assert.equal(matched.result.audit.graph.size,1);
  assert.equal(matched.result.audit.decision,"refuted");
  await page('document.getElementById("wPath").open=true');
  for(const w of widths)await dimensions(w);
  if(process.argv.includes("--capture")){
    const shot=await command("Page.captureScreenshot",{format:"png",captureBeyondViewport:true});
    fs.writeFileSync(path.join(dir,"browser-match.png"),Buffer.from(shot.data,"base64"));
  }
  await page('document.getElementById("wMore").open=true; document.getElementById("wExtra").children[7].click()');
  assert.equal(await field("wAmount"),"2가지가 가능합니다");
  assert.equal(await field("wSave","hidden"),true);
  await page('document.querySelectorAll("#wEvidence .w-options button")[1].click()');
  assert.equal(await field("wBadge"),"일대일 검산 완료",await field("wNotice"));
  const selected=await field("wGroups");
  await click("wUndo");
  await page('document.querySelectorAll("#wEvidence .w-options button")[0].click()');
  assert.equal(await field("wBadge"),"일대일 검산 완료");
  assert.notEqual(await field("wGroups"),selected);
  await click("wUndo");
  await page('document.getElementById("wExtra").children[8].click()');
  assert.equal(await field("wAmount"),"가능한 배정이 없습니다");
  assert.match(await field("wEvidence"),/A, B, C.*3개.*X, Y.*2개/);
  for(const w of widths)await dimensions(w);
  await choose(matchFile,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("대조")'),"match restore");
  assert.equal(await field("wAmount"),"3쌍 모두 확인");
  matched.result.audit.graph.size=0;
  const invalid=path.join(downloads,"invalid-pairs.json");
  fs.writeFileSync(invalid,JSON.stringify(matched),{flag:"wx"});
  await choose(invalid,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("손상")'),"reject invalid pairs");
  assert.equal(await field("wAmount"),"3쌍 모두 확인");
  await page('document.getElementById("wMore").open=true;document.getElementById("wExtra").children[9].click()');
  assert.equal(await field("wAmount"),"접수 → 번역 → 날인 → 봉함");
  assert.match(await field("wEvidence"),/4B.*반례.*봉함/);
  assert.equal(await field("wSource","hidden"),false);
  assert.equal(await field("wData","rows"),2);
  const policyFile=path.join(downloads,"AX-ZERO-policy.json");
  await page('document.getElementById("wDirect").children[2].click()');
  assert.equal(await field("wAmount"),"아니요",await field("wWhy"));
  assert.match(await field("wEvidence"),/초안.*반례/);
  assert.match(await field("wConditions"),/입장이 불가능/);
  await click("wSave");
  await until(()=>fs.existsSync(policyFile)&&fs.statSync(policyFile).size>10,"save policy");
  const policy=JSON.parse(fs.readFileSync(policyFile,"utf8"));
  assert.deepEqual(policy.result.audit.core,[1,2]);
  assert.deepEqual(policy.result.audit.counterexample,[-1,-2]);
  assert.equal(policy.result.audit.checks,4);
  await page('document.getElementById("wPath").open=true');
  for(const w of widths)await dimensions(w);
  if(process.argv.includes("--capture")){
    const shot=await command("Page.captureScreenshot",{format:"png",captureBeyondViewport:true});
    fs.writeFileSync(path.join(dir,"browser-policy.png"),Buffer.from(shot.data,"base64"));
  }
  const extra=async i=>page('document.getElementById("wMore").open=true;document.getElementById("wExtra").children['+i+'].click()');
  await extra(10);
  const undecided=await field("wQuestion","value");
  assert.equal(await field("wAmount"),"근거 부족");
  assert.equal(await field("wSave","hidden"),true);
  assert.match(await field("wEvidence"),/사진이 있다.*맞나요/);
  for(const w of widths)await dimensions(w);
  await page('document.querySelectorAll("#wEvidence .w-options button")[0].click()');
  assert.equal(await field("wAmount"),"예",await field("wNotice"));
  assert.match(await field("wQuestion","value"),/사진이 있다\./);
  await click("wUndo");
  assert.equal(await field("wQuestion","value"),undecided);
  await page('document.querySelectorAll("#wEvidence .w-options button")[1].click()');
  assert.match(await field("wQuestion","value"),/사진이 없다\./);
  assert.equal(await field("wAmount"),"근거 부족");
  await click("wUndo");
  assert.equal(await field("wQuestion","value"),undecided);
  await extra(11);
  assert.equal(await field("wAmount"),"조건 충돌");
  assert.equal(await field("wSave","hidden"),true);
  assert.match(await field("wConditions"),/지킬 수 없는 조건/);
  await extra(12);
  assert.equal(await field("wAmount"),"근거 부족");
  assert.match(await field("wEvidence"),/4B.*반례.*열쇠/);
  assert.equal(await field("wSource","hidden"),false);
  await page('document.querySelector("#wSource button").click()');
  assert.equal(await field("wSource","hidden"),true);
  assert.equal(await field("wAmount"),"근거 부족");
  await extra(13);
  assert.equal(await field("wAmount"),"아니요");
  assert.match(await field("wEvidence"),/다른 결론/);
  await extra(14);
  assert.equal(await field("wAmount"),"4쌍 모두 확인");
  assert.match(await field("wGroups"),/물결국수풀잎김밥바위과일산새감자/);
  assert.match(await field("wEvidence"),/4B.*반례/);
  await choose(policyFile,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("대조")'),"policy restore");
  assert.equal(await field("wAmount"),"아니요");
  policy.result.audit.core.pop();
  const modified=path.join(downloads,"altered-policy.json");
  fs.writeFileSync(modified,JSON.stringify(policy),{flag:"wx"});
  await choose(modified,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("손상")'),"reject tampered policy");
  assert.equal(await field("wAmount"),"아니요");
  for(const w of widths)await dimensions(w);
  await click("wClear");
  assert.equal(await field("wData","rows"),6);
  await page('document.getElementById("wQuestion").value="방문이 3회 이상인 사람은 누구야? 소라는 방문 2회, 분류 일반. 아라는 방문 4회, 분류 특별."');
  await click("wRun");
  assert.equal(await field("wAmount"),"아라");
  assert.equal(await field("wRecordTable","hidden"),false);
  await page('document.getElementById("wQuestion").dispatchEvent(new Event("input"))');
  assert.equal(await field("wBody","hidden"),true);
  assert.equal(await field("wAmount"),"—");
  await choose(workfile,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("대조")'),"work restore");
  assert.equal(await field("wAmount"),"75");
  receipt.input.records=receipt.input.records.replace("서관,유효,21","서관,유효,22");
  const edited=path.join(downloads,"wrong-work.json");
  fs.writeFileSync(edited,JSON.stringify(receipt),{flag:"wx"});
  await choose(edited,"#wUpload");
  await until(()=>page('document.getElementById("wLoad").textContent.includes("손상")'),"work rejection");
  assert.equal(await field("wAmount"),"75");
  await click("classicTab");
  assert.equal(await field("classic","hidden"),false);
  assert.equal(await field("workMain","hidden"),true);
  for(const w of [320,390,768,1366])await dimensions(w);
  await page('document.getElementById("replay").click()');
  assert.equal(await page('document.getElementById("amount").textContent'),"6");
  const values="6,10,7\n9,6,3";
  await page('document.getElementById("series").open=true');
  await page('document.getElementById("changes").value='+JSON.stringify(values));
  await page('document.getElementById("changes").dispatchEvent(new Event("input"));document.getElementById("compare").click()');
  assert.equal(await page('document.getElementById("comparison").textContent.includes("3세트")'),true);
  for(const w of [320,390,768,1366])await dimensions(w);
  await page('document.getElementById("save").click()');
  const saved=path.join(downloads,"AX-ZERO-result.json");
  await until(()=>fs.existsSync(saved)&&fs.statSync(saved).size>20,"saved JSON");
  const record=JSON.parse(fs.readFileSync(saved,"utf8"));
  assert.equal(record.value,6);
  assert.deepEqual(record.variations.results.map(x=>x.value),[2,3]);
  assert.ok(record.lab.active.queries>0);
  await command("Page.reload",{ignoreCache:true});
  await until(()=>page('document.getElementById("amount")?.textContent==="5"'),"fresh state");
  await click("classicTab");
  await choose(saved);
  await until(()=>page('document.getElementById("loadStatus").textContent.includes("일치합니다")'),"open saved certificate");
  assert.equal(await page('document.getElementById("changes").value'),values);
  record.variations.results[0].value++;
  const tampered=path.join(downloads,"changed.json");
  fs.writeFileSync(tampered,JSON.stringify(record),{flag:"wx"});
  await choose(tampered);
  await until(()=>page('document.getElementById("loadStatus").textContent.includes("손상")'),"reject altered file");
  assert.equal(await page('document.getElementById("comparison").textContent.includes("2세트")'),true);
  await page('document.getElementById("clear").click()');
  assert.equal(await page('document.getElementById("detail").hidden'),true);
  assert.deepEqual(contacts,[]);
  assert.deepEqual(exceptions,[]);
  console.log(JSON.stringify({widths:[320,390,768,1366],offline:true,networkRequests:contacts.length,
    workExamples:24,policyRestore:true,policyChoices:true,policyReject:true,policyReplay:true,liveDraftReceipt:true,matchRestore:true,matchChoices:true,matchReject:true,orderRestore:true,orderReject:true,orderAmbiguous:true,orderConflict:true,clarifyUndo:true,workSaved:fs.statSync(workfile).size,workReject:true,oldMode:true,saved:fs.statSync(saved).size,reloaded:true,alteredRejected:true,retainedGood:true}));
}
const guard=setTimeout(()=>{browser.kill();process.exit(2)},60000);
main().catch(e=>{console.error(e.stack||e);process.exitCode=1}).finally(async()=>{
  clearTimeout(guard);
  if(ws?.readyState===1){
    try{ws.send(JSON.stringify({id:++seq,method:"Browser.close"}))}catch(_){}
    ws.close();
    await pause(500);
  }
  if(browser.exitCode===null)browser.kill();
});
