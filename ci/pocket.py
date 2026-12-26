"""Offline interoperability. Only synthetic files are sent to the local test browser."""
import base64
import hashlib
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT=Path(__file__).resolve().parents[1]
HTML=ROOT/"packaging"/"AXI-Pocket.html"
ZIP=ROOT/"packaging"/"AXI-0cb76c4.zip"
DIGEST="d83c00bd5b06e602baea0cd723b038d60e430af134094682327473738d403c71"


def suite():
    header="코드,품목,수량\n"
    data="\ufeff"+header+'01,"소형, 램프",3\n1,램프,4\n'
    q="코드=01 -> 수량"
    a=("목록.CSV",data)
    b=("b.tsv","수량\t코드\n3\t01\n")
    yield "quoted","품목=소형, 램프 -> 수량",[a]
    yield "digits","코드=1 -> 수량",[a]
    yield "two","품목=소형, 램프 & 코드=01 -> 수량",[a]
    yield "duplicate",q,[a,b]
    yield "order",q,[b,a]
    yield "eight",q,[(str(i)+".csv",data) for i in range(8)]
    yield "late",q,[a,("b.tsv",b[1]+"3\t01\n"*200+"4\t01\n")]
    yield "many",q,[a,("b.tsv",b[1]+"".join(str(i)+"\t01\n" for i in range(9)))]
    yield "inert",q,[("markup.csv",header+"01,x,<img src=x onerror=alert(1)>")]
    yield "escaped",q,[("f.csv",header+'01,x,"15"" led"')]
    yield "emoji","품목=빛🔦 -> 수량",[("x.csv",header+"01,빛🔦,0")]
    yield "missing","코드=00 -> 수량",[a]
    yield "query","목록?",[a]
    yield "multi","코드=01 & 코드=01 -> 수량",[a]
    yield "column","코드=01 -> 위치",[a]
    for name,value in [
        ("empty",""),("empty-cell",header+"01,x,"),("blank-line",header+"\n"),
        ("extra-column",header+"x,y,z,w"),("long",header+"01,x,"+"1"*476),
        ("limit",header+"01,x,"+"1"*475),("bad-bytes",b"\xff"),
        ("bad-quote",header+'01,x,"3'),("bad-header","코드,코드,수량\n01,a,b"),
        ("tab",header+"01,\tx,3"),("line-join",header+'01,"x\ny",3'),
        ("null",header+"01,x,\x00"),("crlf",data.replace("\n","\r\n")),
        ("space",header+"01,x,3 "),("control",header+"01,x,\u2028"),
        ("bom-only","\ufeff"),("nonascii",header+"01,x,123원")]:
        yield name,q,[("input.csv",value)]


def build(folder):
    with zipfile.ZipFile(ZIP) as z:
        z.extract("axi.pyz",folder)
    sys.path.insert(0,str(folder/"axi.pyz"))
    from axi.model import offline_ask
    rows=[]
    for name,q,docs in suite():
        files=[]
        paths=[]
        for filename,value in docs:
            data=value.encode() if isinstance(value,str) else value
            path=folder/filename
            path.write_bytes(data)
            paths.append(path)
            files.append([filename,base64.b64encode(data).decode()])
        answer=offline_ask(q,paths)
        if answer.get("input_receipt"):
            assert offline_ask(q,paths,recheck=answer["input_receipt"])==dict(answer,rechecked=True)
        rows.append(dict(name=name,q=q,files=files,expected=answer))
    return rows


def envelopes(folder):
    from axi import node
    import struct
    def make(a=b"control",b=b"data",*,uid=2,kind=3,flags=0,start=65,n=2,change=False,blank=False):
        x=node.ENTRY.pack(bytes([1])*16,1,0,0,64,1,node.sha(b"x"),len(a))+a
        y=node.ENTRY.pack(bytes([uid])*16,kind,flags,0,start,n,node.sha(b"yz"),len(b))+b
        index=x+y
        return node.HEADER.pack(node.MAGIC,0,1,2,67,len(index),node.sha(index))+(b"xy!" if change else b"xyz")+index
    plain=make()
    variants={
        "plain":plain,"mixed":make("도구1".encode(),"조회".encode()),
        "maxname":make(b"a"*80,b"constructor"),"longname":make(b"a"*81),
        "payload":make(change=True),"header":b"!"+plain[1:],"short":plain[:45],
        "trailing":plain+b"a","index":plain[:-1]+b"z",
        "gap":make(start=66,n=1),"overlap":make(start=64),"empty":make(n=0),
        "id":make(uid=1),"name":make(b"same",b"same"),"badutf":make(b"\xfe"),
        "bom":make(b"\xef\xbb\xbfmy"),"zero":make(b""),"flags":make(flags=1),
        "kind":make(kind=4),"controls":make(kind=1),"bignum":make(start=2**63+1),
        "end":make(n=1),"letters":make("ㄱ".encode()),"newline":make(b"abc\n"),
        "many":node.pack([("control",1,b"ok")]+[(f"item{i}",2,b"x") for i in range(63)])
    }
    rows=[]
    for name,raw in variants.items():
        path=folder/(name+".axnode")
        path.write_bytes(raw)
        checks=[]
        for full in (False,True):
            try:
                result=node.inspect_file(path,verify=full)
                checks.append(True if full else result["entries"])
            except (ValueError,OSError):
                checks.append(False)
        rows.append(dict(name=name,data=base64.b64encode(raw).decode(),checks=checks))
    (folder/"envelopes.json").write_text(json.dumps(rows),encoding="ascii")
    return rows[0]["data"]


JS=r"""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {File} from 'node:buffer';
const cases=JSON.parse(readFileSync('cases.json','utf8'));
const reports=[];
for(const {name,q,files,expected} of cases){
  const docs=files.map(([filename,raw])=>new File([Buffer.from(raw,'base64')],filename));
  const actual=await query(q,docs);
  assert.deepStrictEqual(actual,expected,name);
  const pin=expected.input_receipt;
  assert.deepStrictEqual(await query(q,docs,pin),{...expected,rechecked:true});
  assert.equal((await query(q+'x',docs,pin)).reason,'inputs_changed');
  if(name==='duplicate'){
    assert.equal((await query(q,[...docs].reverse(),pin)).reason,'inputs_changed');
    assert.equal((await query(q,[new File([docs[0]],'x.tsv'),docs[1]],pin)).reason,'inputs_changed');
    assert.equal((await query(q,[new File([docs[0],'x'],'x.csv'),docs[1]],pin)).reason,'inputs_changed');
  }
  reports.push({name,status:actual.status,reason:actual.reason??null});
}
assert.equal((await query("a=b -> c",[new File([new Uint8Array(524289)],"q.csv")])).reason,"file_limit");
assert.equal((await query("a=b -> c",Array(9).fill(new File([""],"q.csv")))).reason,"file_limit");
const envelopes=JSON.parse(readFileSync("envelopes.json","utf8"));
const summary=[];
for(const {name,data,checks} of envelopes){
  const file=new File([Buffer.from(data,"base64")],name+".axnode");
  for(const mode of [false,true]){
    const calls=[];
    const wrapper={size:file.size,slice:(a,b)=>{calls.push([a,b]);return file.slice(a,b)}};
    let result;
    try{ result=await inspectNode(wrapper,mode); }catch{ result=null; }
    const goal=checks[Number(mode)];
    assert.equal(!!result,!!goal,name);
    if(result){
      assert.equal(result.payloads_verified,mode);
      assert.deepStrictEqual({...result.entries},checks[0],name);
      const span=Object.values(checks[0]).sort((a,b)=>a.offset-b.offset);
      const end=span.at(-1).offset+span.at(-1).size;
      const expected=[[0,64],[end,file.size]];
      if(mode) for(const item of span)expected.push([item.offset,item.offset+item.size]);
      assert.deepStrictEqual(calls,expected);
    }
    summary.push([name,mode,!!result,calls.length]);
  }
}
await assert.rejects(()=>inspectNode({size:67108865},true));
await assert.rejects(()=>inspectNode(new File([Buffer.from(envelopes[0].data,"base64")],"x"),true,()=>false));
Object.defineProperty(globalThis,'crypto',{value:undefined});
assert.equal((await query("a=b -> c",[new File(["a,c\nb,1"],"a.csv")],"0".repeat(64))).reason,"crypto_required");
console.log(JSON.stringify({reports,summary}));
"""


def compare(folder,rows):
    text=HTML.read_text(encoding="utf8")
    for bad in ("fetch(","XMLHttpRequest","sendBeacon","indexedDB","localStorage","sessionStorage",
                "innerHTML","eval(","<script src=","<link ","<iframe","WebSocket("):
        assert bad not in text,bad
    assert "connect-src 'none'" in text
    (folder/"cases.json").write_text(json.dumps(rows),encoding="ascii")
    engine=text.split("<script>")[1].split("const el=id=>")[0]
    (folder/"check.mjs").write_text(engine+JS,encoding="utf8")
    result=subprocess.run(["node","check.mjs"],cwd=folder,capture_output=True,timeout=40)
    if result.returncode:
        raise RuntimeError(result.stderr[:1100])
    cases=json.loads(result.stdout)
    print("POCKET_CHECKS",json.dumps(dict(cases=cases["reports"],sectors=cases["summary"],
          lf=hashlib.sha256(text.encode()).hexdigest(),html=hashlib.sha256(HTML.read_bytes()).hexdigest(),
          suite=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
          node=subprocess.check_output(["node","--version"]).decode().strip())),flush=True)

def browser(folder,sample):
    import http.client
    import socket
    import time
    driver=shutil.which("chromedriver")
    if not driver:
        print('POCKET_UI {"status":"NOT_RUN","reason":"no_driver"}')
        return
    with socket.socket() as local:
        local.bind(("127.0.0.1",0))
        port=local.getsockname()[1]
    proc=subprocess.Popen([driver,"--port="+str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    session=""
    def request(path,payload=None,method="POST"):
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=35)
        try:
            conn.request(method,session+path,json.dumps(payload) if payload is not None else None,
                         {"Content-Type":"application/json"})
            r=conn.getresponse()
            value=json.loads(r.read())["value"]
            if r.status!=200:
                raise RuntimeError(str(value)[:700])
            return value
        finally:
            conn.close()
    try:
        for _ in range(100):
            try:
                request("/status",method="GET")
                break
            except OSError:
                time.sleep(.1)
        args=["--headless=new","--disable-background-networking","--no-first-run",
              "--disable-sync","--disable-extensions","--host-resolver-rules=MAP * ~NOTFOUND",
              "--user-data-dir="+str(folder/"profile")]
        res=request("/session",{"capabilities":{"alwaysMatch":{"browserName":"chrome",
                    "goog:chromeOptions":{"args":args}}}})
        session="/session/"+res["sessionId"]
        request("/url",{"url":HTML.resolve().as_uri()})
        data=[]
        for width in (320,390,768,1280):
            request("/goog/cdp/execute",{"cmd":"Emulation.setDeviceMetricsOverride",
                    "params":dict(width=width,height=760,deviceScaleFactor=1,mobile=width<500)})
            row=request("/execute/async",{"args":[sample],"script":r"""
const done=arguments[arguments.length-1];
(async()=>{
  const need=(condition,label)=>{if(!condition) throw Error(label)};
  const testWidth=()=>need(document.documentElement.scrollWidth<=innerWidth,"overflow "+innerWidth);
  const by=id=>document.getElementById(id);
  const pick=by("pick"),q=by("q"),pin=by("pin"),ask=by("ask");
  by("clear").click();
  testWidth();
  const transfer=new DataTransfer();
  const value="<img src=x onerror=alert(1)>"+"Q".repeat(250);
  transfer.items.add(new File(["코드,수량\n01,"+value],"긴이름".repeat(24)+".csv"));
  pick.files=transfer.files;
  pick.dispatchEvent(new Event("change"));
  q.value="코드=01 -> 수량";
  const run=async()=>{
    ask.click();
    for(let i=0;i<100 && ask.disabled;i++) await new Promise(r=>setTimeout(r,15));
    need(!ask.disabled && !by("result").hidden,"unavailable");
  };
  await run();
  need(by("value").textContent===value && !document.querySelector("img"),"unsafe text");
  testWidth();
  const previous=by("receipt").value;
  need(previous.length===64,"receipt");
  pin.value=previous;
  await run();
  need(by("explain").textContent.includes("일치합니다"),"receipt mismatch");
  q.value+="2";
  q.dispatchEvent(new Event("input"));
  need(by("result").hidden && !by("value").textContent,"stale input");
  await run();
  need(by("result").dataset.state==="HOLD" && !by("receipt").value,"changed");
  by("clear").click();
  need(!q.value && !pin.value && !pick.files.length && !by("list").textContent,"clear");
  pick.files=transfer.files;q.value="코드=01 -> 수량";
  ask.click();by("clear").click();
  await new Promise(r=>setTimeout(r,100));
  need(by("result").hidden && !by("quotes").textContent,"async stale");
  by("review").open=true;
  const sample=new DataTransfer();
  const bytes=Uint8Array.from(atob(arguments[0]),v=>v.charCodeAt(0));
  sample.items.add(new File([bytes],"test.axnode"));
  const node=by("node");node.files=sample.files;
  const inspect=async id=>{
    by(id).click();
    for(let i=0;i<100 && by(id).disabled;i++) await new Promise(r=>setTimeout(r,15));
    return by("nodeState").textContent;
  };
  need((await inspect("directory")).includes("본문 미검사"),"directory");
  need((await inspect("verify")).includes("각 섹터") && by("sectors").children.length===2,"sectors");
  testWidth();
  bytes[64]=0;
  const bad=new DataTransfer();
  bad.items.add(new File([bytes],"broken.axnode"));
  node.files=bad.files;node.dispatchEvent(new Event("change"));
  need((await inspect("verify")).includes("목차와 다릅니다")&&!by("sectors").children.length,"tamper");
  by("dropNode").click();
  need(!node.files.length && !by("nodeState").textContent,"drop");
  need(!performance.getEntriesByType("resource").length,"network");
  return {width:innerWidth,ok:true};
})().then(done).catch(e=>done({error:String(e)}));
"""})
            print("LAYOUT",row,flush=True)
            assert row==dict(width=width,ok=True),row
            data.append(row)
        print("POCKET_UI",json.dumps(dict(status="PASS",chrome=res["capabilities"]["browserVersion"],data=data)))
    finally:
        try:
            if session:
                request("",method="DELETE")
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__=="__main__":
    assert sys.flags.optimize==0 and hashlib.sha256(ZIP.read_bytes()).hexdigest()==DIGEST
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        table_rows=build(folder)
        sample=envelopes(folder)
        compare(folder,table_rows)
        browser(folder,sample)
