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
async function choose(target){
  const {root}=await command("DOM.getDocument");
  const {nodeId}=await command("DOM.querySelector",{nodeId:root.nodeId,selector:"#upload"});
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
    saved:fs.statSync(saved).size,reloaded:true,alteredRejected:true,retainedGood:true}));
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
