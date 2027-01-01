"""Test the extracted 1.7 files, including offline Chrome and the isolated zipapp."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]

sys.path.insert(0,str(ROOT/"packaging"))
import argparse,hashlib,io,json,os,shutil,subprocess,zipfile
from tempfile import TemporaryDirectory
from zero_work_build import bundle,browser,WEB,old
from axi.zero_work import answer,verify


def sha(body):
    return hashlib.sha256(body).hexdigest()


def check(folder,names):
    seen=set()
    for line in (folder/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        want,name=line.split()
        assert name in names and name not in seen
        assert sha((folder/name).read_bytes())==want
        seen.add(name)
    assert seen==names


def cli(work):
    base=[sys.executable,"-I","-B","-X","utf8",str(work/"AX-ZERO.pyz")]
    examples=json.loads(old.text(WEB/"examples.json"))
    for i,item in enumerate(examples):
        q,data=item["question"],item["records"]
        draft=item["trial"]["draft"] if "trial" in item else None
        compare=item.get("compare")
        expected=answer(q,data or None,draft=draft,compare=compare)
        opts=["work","--json"]
        if draft is not None:
            r=item["trial"]
            path=ROOT/"reports"/str(r["run"])/"linux.jsonl"
            archived=[x for x in map(json.loads,path.read_bytes().splitlines()) if (x.get("name")==r["name"] and x["case"] in ("draft","policy_demo")) or
                       x.get("result",{}).get("name")==r["name"]]
            assert len(archived)==1
            found=archived[0]
            raw=(found["result"]["call"] if found["case"] in ("order_prediction","assignment_prediction") else
                 found["call"] if "call" in found else found["result"]["calls"][0])
            assert raw["output"]==r["output"] and raw["reply"]==draft
            opts+=["--draft",json.dumps(draft)]
        elif compare:
            opts+=["--compare",compare]
        content=q+"\n"+data if data else q
        if i==2:
            opts.append(q)
            content=data
        completed=subprocess.run(base+opts,input=content.encode(),capture_output=True,cwd=work,timeout=30)
        assert completed.returncode==(3 if i in (5,12,13,15,16,19,20,21) else 0),(i,completed.stdout[:260],completed.stderr[:360])
        reply=json.loads(completed.stdout)
        assert reply==expected,(i,reply,expected)
        if i!=5:
            assert verify(q,data or None,reply,draft=draft)
        if i in (5,12,13,15,16,19,20,21):
            assert "value" not in reply
    classic=subprocess.run(base+["--demo","--lab","--json"],cwd=work,capture_output=True,timeout=30)
    assert classic.returncode==0,classic.stderr[:300]
    assert json.loads(classic.stdout)
    return len(examples)


def browse(work,capture):
    exe=shutil.which("google-chrome") or shutil.which("chromium")
    if not exe and os.name=="nt":
        for base in ("PROGRAMFILES","PROGRAMFILES(X86)","LOCALAPPDATA"):
            for sub in ("Google/Chrome/Application/chrome.exe","Microsoft/Edge/Application/msedge.exe"):
                file=Path(os.environ.get(base,""))/sub
                if file.is_file():
                    exe=str(file)
                    break
            if exe:
                break
    assert exe,"no Chrome or Edge on hosted runner"
    cmd=["node",str(ROOT/"ci"/"zero_work_roundtrip.cjs"),exe,str(work/"AX-ZERO.html")]
    if capture:
        cmd.append("--capture")
    run=subprocess.run(cmd,text=True,encoding="utf8",capture_output=True,cwd=work,timeout=90)
    if run.returncode:
        print(run.stdout[-500:],run.stderr[-1600:])
        raise AssertionError("offline browser test")
    return json.loads(run.stdout)


def main():
    parser=argparse.ArgumentParser()
    for arg in ("dist","emit","capture"):
        parser.add_argument("--"+arg,action="store_true")
    args=parser.parse_args()
    body=bundle()
    html=browser()
    if args.dist:
        folder=ROOT/"zero-dist"/"1.7"
        check(folder,{"AX-ZERO.zip","AX-ZERO.html"})
        assert body==(folder/"AX-ZERO.zip").read_bytes()
        assert html==(folder/"AX-ZERO.html").read_bytes()
        body=(folder/"AX-ZERO.zip").read_bytes()
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work=Path(tmp)/"AX ZERO 실험 & 경로"
        work.mkdir()
        expected={"AX-ZERO.html","AX-ZERO.pyz","AX-ZERO.cmd","START.md","CALCULATIONS.md"}
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            assert set(z.namelist())==expected|{"SHA256SUMS.txt"}
            assert len(z.namelist())==len(expected)+1 and z.testzip() is None
            z.extractall(work)
        check(work,expected)
        assert html==(work/"AX-ZERO.html").read_bytes()
        assert b'start "" "%~dp0AX-ZERO.html"' in (work/"AX-ZERO.cmd").read_bytes()
        count=cli(work)
        ui=browse(work,args.capture)
        print("R001 "+json.dumps(dict(case="package",os=sys.platform,dist=args.dist,zip=sha(body),
              html=sha(html),pyz=sha((work/"AX-ZERO.pyz").read_bytes()),cli=count,ui=ui)))
        if args.emit:
            old.emit("ZIP",body)
            old.emit("HTML",html)
        if args.capture:
            old.emit("SCREENPOLICY",(work/"browser-policy.png").read_bytes())
            old.emit("SCREENMATCH",(work/"browser-match.png").read_bytes())
            old.emit("SCREENORDER",(work/"browser-order.png").read_bytes())
            for width in (390,1366):
                old.emit("SCREEN"+str(width),(work/("browser-"+str(width)+".png")).read_bytes())


if __name__=="__main__":
    main()
