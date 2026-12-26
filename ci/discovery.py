"""Pinned functional comparison. Always build all four versions before browsing."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ("AXI-1588002.zip","446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88")


def offline(event,args):
    if event.startswith("socket.") or event in ("os.system","subprocess.Popen"):
        os._exit(98)


def worker(target,mode):
    sys.path.insert(0,target)
    from axi import registry,storage,transform,model
    from axi.__main__ import automatic
    assert str(registry.__file__).startswith(target)
    model.Ollama.generate = lambda *a,**k: os._exit(97)
    if mode!="window":
        sys.addaudithook(offline)
    task = json.loads(Path("fixtures/settlement.json").read_bytes())
    rid = storage.submit(task)
    assert automatic(rid)["events"][-1]["state"]=="COMPLETED"
    key = registry.extract(rid)["node"]
    registry.verify(key,1)
    registry.change(key,1,"promote","synthetic")
    assert registry.extract(rid,"compact.v2")["version"]==2
    names = {(key,1):"S1",(key,2):"S2"}
    for name in ("prices","amounts"):
        spec = json.loads(Path("fixtures/cart.json").read_bytes())
        spec["objective"] = spec["requirements"][0]["text"] = "Synthetic net "+name
        pairs = [[{name:xs,"discount":k},y] for xs,k,y in [([12,8],3,17),([1],4,0),([9,5,1],3,12)]]
        options = {}
        if name=="prices":
            options["ceiling"] = 50000
            pairs.append([{name:[50011],"discount":3},50000])
        spec["case"] = pairs[0][0]
        plan = transform.induce(spec,pairs,**options)
        item = transform.induce(spec,pairs,plan["evidence"],**options)
        names[(item["node"],1)] = name
    def capture():
        with registry.registry() as db:
            return [db.execute("SELECT * FROM "+table+" ORDER BY rowid").fetchall()
                    for table in ("tasks","receipts","versions","changes","active")]
    prior = capture()
    s = ["S1","S2"]
    t = ["amounts","prices"]
    cases = [(key,s),("백엔드.axnode",s),("backend",s+t),("정산",s),("settlement",s),
             ("transform",t),("상한",["prices"]),("ceiling",["prices"]),("prices",["prices"]),
             ("amounts",["amounts"]),("백엔드 상한",["prices"]),("backend amounts",["amounts"]),
             ("백엔드 정산",s),("정산 승격",["S1"]),("상한 초안",["prices"]),
             ("미등록단어",[]),("pricesx",[])]
    rows = []
    for term,expected in cases:
        hits = registry.search(term)
        observed = sorted(names[(r["node"],r["version"])] for r in hits)
        rows.append(dict(term=term,expected=sorted(expected),observed=observed))
        if mode!="base":
            assert observed==sorted(expected),rows[-1]
            result = registry.discover(term)
            assert result["status"]==("CHOOSE" if len(hits)>1 else "FOUND" if hits else "NO_MATCH")
            assert all(set(r)=={"node","name","version","family","status","sha256"} for r in result["candidates"])
    if mode=="window":
        from axi import ui
        root = ui.tk.Tk()
        errors = []
        root.report_callback_exception = lambda *args: errors.append(str(args[1]))
        desk = ui.Desk(root)
        desk.experiences()
        win = desk.manager
        for term in ("백엔드 정산","backend",key):
            win.term.set(term)
            win.reload()
            root.update()
            assert win.item is None and not win.list.selection()
            assert all(b.instate(["disabled"]) for b in win.buttons.values())
        win.list.selection_set("0")
        root.update()
        assert win.item["version"]==1 and win.buttons["export"].instate(["!disabled"])
        win.term.set("  BACKEND   AMOUNTS  ")
        win.reload()
        root.update()
        assert win.item["status"]=="draft" and win.buttons["export"].instate(["disabled"])
        win.term.set("pricesx")
        win.reload()
        root.update()
        assert not win.items and win.item is None and not errors,errors
        desk.worker.shutdown()
        root.destroy()
    assert prior==capture()
    assert registry.route(task)["version"]==1
    assert transform.lookup(spec) is None
    print(json.dumps(rows))


def run(archive=None,mode="current"):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if archive:
            path = ROOT/"packaging"/archive[0]
            assert hashlib.sha256(path.read_bytes()).hexdigest()==archive[1]
            with zipfile.ZipFile(path) as z:
                z.extractall(folder)
            target = folder/"axi.pyz"
        else:
            target = ROOT/"src"
            (folder/"fixtures").mkdir()
            for name in ("settlement.json","cart.json"):
                (folder/"fixtures"/name).write_bytes((ROOT/"fixtures"/name).read_bytes())
        result = subprocess.run([sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),str(target),mode],
                                cwd=folder,capture_output=True,timeout=55)
        if result.returncode:
            raise RuntimeError(result.stderr[-1100:])
        return json.loads(result.stdout)


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)==3:
        worker(*sys.argv[1:])
    else:
        for arm,archive in (("base",BASE),("current",None)):
            print("LOOKUP_ROWS",json.dumps(dict(arm=arm,rows=run(archive,arm))),flush=True)
