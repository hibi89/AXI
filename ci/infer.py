"""Compare uncapped training and active cap inference in separate temporary ledgers."""
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from label_study import offline, pair, ROOT


CART = Path.cwd()/"fixtures/cart.json"
SEED = "eba0d6fb15ac583e505923c960548fe85b13f199"
CURRENT = ROOT/"packaging"/"AXI-c47f5c1.zip"
CURRENT_HASH = "56010ca31e0130dc89adc35f373769f201b7b67a3974b828c226d6d0bb99a327"


def challenge(kind, edge):
    from axi import registry, storage, transform
    from axi.__main__ import automatic

    def expected(x):
        total = sum(x["prices"])
        result = max(0, total-x["discount"])
        if kind == "cap":
            return min(result, edge)
        if kind == "interval":
            return max(0, result-int(edge <= total <= (200 if edge == 101 else edge+50)))
        return result

    training = [pair(3,[12,8],3),pair(3,[1],4),pair(3,[9,5,1],3)]
    task = json.loads(CART.read_bytes())
    task["case"] = training[0][0]
    for x,y in training:
        assert expected(x)==y
    edge_case=dict(prices=[edge+3],discount=1)
    correct=expected(edge_case)
    from axi.expression import Program
    baseline=transform.induce(task,training)
    assert baseline["status"]=="PROPOSED"
    unbounded=Program(baseline["plan"]["expression"]).run(edge_case)
    assert unbounded!=correct
    training.append([edge_case,correct])
    probe=transform.induce(task,training,infer_ceiling=True)
    assert probe["status"]=="HOLD" and probe["reason"]=="probe_ceiling"
    assert "answer" not in probe and "plan" not in probe
    fifth=probe["next_input"]
    row=dict(kind=kind,edge=edge,initial=unbounded,expected=correct,question=fifth,
             response=expected(fifth),model_calls=probe["model_calls"],new=[])
    def teach(value):
        examples=training+[[fifth,value]]
        proposal=transform.induce(task,examples,infer_ceiling=True)
        if proposal["status"]=="HOLD":
            return dict(state="HOLD",reason=proposal["reason"])
        assert proposal["model_calls"]==0 and proposal["inferred_ceiling"]==correct
        draft=transform.induce(task,examples,proposal["evidence"],infer_ceiling=True)
        assert draft["status"]=="DRAFT"
        key=draft["node"]
        ref=key,1,registry.search(key)[0]["sha256"]
        q=transform.review_challenge(*ref)
        assert not q["reask"] and not any(x in q["cases"] for x,y in examples)
        result=transform.check_lesson(*ref,q,[expected(x) for x in q["cases"]],reanswers=[])
        assert not transform.lookup(task)
        return dict(state=result["state"],n=result["n"],key=key,cap=correct)
    learned=teach(expected(fifth))
    row["state"]=learned["state"]
    if kind=="interval":
        assert learned["state"]=="HOLD" and correct!=expected(fifth)
        row["reason"]=learned["reason"]
        control=teach(correct)
        assert control["state"]=="quarantined" and not transform.lookup(task)
        row["wrong_control"]=control["state"]
        return row
    assert learned["state"]=="validated" and learned["n"]==4
    registry.change(learned["key"],1,"promote","synthetic")
    for total,scalar in [(edge+1,2),(edge+2,2),(edge+3,2),(edge+12,2),(5,7)]:
        x=dict(prices=[1,total-1],discount=scalar)
        assert x!=fifth and x not in [p[0] for p in training]
        rid=storage.submit(dict(task,case=x))
        events=automatic(rid)["events"]
        assert events[-1]["state"]=="COMPLETED"
        detail=events[-2]["detail"]
        y=json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
        row["new"].append(dict(x=x,value=y,expected=expected(x),calls=detail["model_calls"],route=detail["route"]))
    return row


def probe():
    sys.addaudithook(offline)
    sys.path.insert(0,str(Path("axi.pyz").resolve()))
    from axi import model, transform
    model.Ollama.generate = lambda *a,**kw: sys.exit(97)
    assert str(transform.__file__).startswith(str(Path("axi.pyz").resolve()))
    points = random.Random(SEED).sample(range(201,100000),24)
    groups = [("cap",50000)]
    groups.extend(("cap" if i < 12 else "interval",n) for i,n in enumerate(points))
    for kind,edge in groups:
        with TemporaryDirectory() as tmp,chdir(tmp):
            row=challenge(kind,edge)
            print("INFER_ROW",json.dumps(row),flush=True)
            assert all(x["expected"]==x["value"] and x["route"]=="L2" and x["calls"]==0 for x in row["new"])


if __name__ == "__main__":
    assert sys.flags.optimize == 0
    if len(sys.argv)>1:
        probe()
    else:
        assert hashlib.sha256(CURRENT.read_bytes()).hexdigest() == CURRENT_HASH
        with TemporaryDirectory() as tmp:
            with zipfile.ZipFile(CURRENT) as z:
                for name in ("axi.pyz","fixtures/cart.json"):
                    z.extract(name,tmp)
            subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"probe"],
                           cwd=tmp,check=True,timeout=390)
