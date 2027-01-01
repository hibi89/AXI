"""Use the two real old HTML documents to make input files for the current build."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/"zero-dist"
OLD={
    "1.1.1":"edfce78c7cfea81786307914331ee1436046bdde5fdec7d2e4197f656fa6430e",
    "1.0":"9842b4bb90705bc90be9dde482e2624763d187ecb2c5ab866291cd5e5a0d6953",
    "1.1":"6af6dc84a3e85c5a8d5539fbf60a4d55ee043453717762c9b4e452e3e12100f3",
}


def browser_path():
    exe=shutil.which("google-chrome") or shutil.which("chromium")
    if exe:
        return exe
    for base in ("PROGRAMFILES","PROGRAMFILES(X86)","LOCALAPPDATA"):
        if base not in os.environ:
            continue
        for sub in ("Google/Chrome/Application/chrome.exe","Microsoft/Edge/Application/msedge.exe"):
            path=Path(os.environ[base])/sub
            if path.is_file():
                return str(path)
    raise RuntimeError("Browser unavailable")


def evaluate(folder,version,body):
    archive=DIST/version/"AX-ZERO.zip"
    if version in OLD:
        assert hashlib.sha256(archive.read_bytes()).hexdigest()==OLD[version]
    with ZipFile(archive) as z:
        html=z.read("AX-ZERO.html").decode()
    tag=version or "current"
    doc=folder/(tag+".html")
    script="<script>(()=>{"+body+"\n})();</script>"
    doc.write_text(html.replace("</body>",script+"</body>"),encoding="utf8")
    out=subprocess.run([browser_path(),"--headless","--disable-gpu","--disable-sync","--no-first-run",
        "--disable-background-networking","--disable-extensions","--no-default-browser-check",
        "--user-data-dir="+str(folder/("profile"+tag)),"--dump-dom",doc.as_uri()],
        capture_output=True,check=True,timeout=45).stdout.decode("utf8","replace")
    result=re.search('data-export="([A-Za-z0-9+/=]+)"',out)
    assert result,tag
    return result[1]


def main():
    assert __debug__
    with ZipFile(DIST/"1.1"/"AX-ZERO.zip") as old,ZipFile(DIST/"1.1.1"/"AX-ZERO.zip") as new:
        pyz=new.read("AX-ZERO.pyz")
        assert pyz==old.read("AX-ZERO.pyz")
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base=Path(tmp)
        common="""
        const bytes=new TextEncoder().encode(JSON.stringify(r));
        document.documentElement.dataset.export=btoa(String.fromCharCode(...bytes));"""
        stock=evaluate(base,"1.0",r"""
        const r=makeRecord(AX_DATA.replay.question,[],AX_DATA.replay.sources,true);
        r.variations=trySeries(r,"6,10,7\n9,6,3");"""+common)
        signed=evaluate(base,"1.1",r"""
        const r=makeRecord("흐름: 5 | 대기 82",[],["a+1","1+a"],true);
        r.variations=trySeries(r,"0\n82\n83");"""+common)
        missed=evaluate(base,"1.1.1",r"""
        const r=makeRecord("흐름: 19 | 포장 13 | 대기 38 | 포장 52 | 화면 24 0",[],
                 ["min(1,a)","a-max(0,a-1)"],true);
        r.variations=trySeries(r,"481\n482\n495");"""+common)
        assert json.loads(base64.b64decode(missed))["lab"]["shared"] is None
        original=json.loads(base64.b64decode(signed))
        assert original["lab"]["sequence"]["predicted"] is None
        output=evaluate(base,"","const files="+json.dumps([stock,signed,missed])+";"+r"""
        const r=[];
        for(const file of files){
          const raw=new TextDecoder().decode(Uint8Array.from(atob(file),c=>c.charCodeAt(0)));
          const verified=recheck(raw);
          putRecord(verified);
          const restored=recheck(JSON.stringify(snapshot));
          if(r.length===2&&restored.lab.shared.x[0]!==482)throw Error("boundary migration");
          const stale=JSON.parse(raw);
          stale.variations.results[0].value++;
          let caught=false;
          try{recheck(JSON.stringify(stale))}catch(_){caught=true}
          r.push({version:restored.version,value:restored.value,rejected:caught,
            values:restored.variations.results.map(x=>x.value),prediction:restored.lab.sequence?.predicted??null});
        }"""+common)
        result=json.loads(base64.b64decode(output))
        assert result==[dict(version="AX ZERO 1.2",value=6,rejected=True,values=[2,3],prediction=None),
                        dict(version="AX ZERO 1.2",value=77,rejected=True,values=[0,0,81],prediction=-1),
                        dict(version="AX ZERO 1.2",value=1,rejected=True,values=[1,0,1],prediction=1)],result
        print("R001 "+json.dumps(dict(case="migration",os=sys.platform,v11_v111_pyz_identical=True,
            v111_pyz_sha=hashlib.sha256(pyz).hexdigest(),original_prediction=None,results=result)))


if __name__=="__main__":
    main()
