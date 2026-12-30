"""Persist evidence for a finite transform in a disposable research workspace."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axi import transform,registry,storage
from axi.task import digest,canonical,parse
from axz_p36 import task
from axz_p38 import ALPHABET,OFFSETS,MAXLEN,inside,check
from axz_p41 import install,pin

SCOPE = dict(alphabet=list(ALPHABET),offsets=list(OFFSETS),maxlen=MAXLEN)
SAMPLE = dict(items=[1,2],offset=1)


def certify():
    t = task(SAMPLE)
    body,seq,hit = transform.lookup(t,automatic=True)
    if not body or hit:
        return None
    verified,n = check(lambda x:sum(x["items"]),body["plan"]["expression"])
    if verified is None or n!=4686:
        return None
    return dict(scope=SCOPE,plan=transform.retry_plan(body,seq,hit),count=n,
                reference="synthetic.sum.v1",contract=digest(transform.contract(t)))


def scoped(t,raw,expected):
    try:
        evidence = parse(raw)
    except (ValueError,RecursionError):
        return "INVALID"
    if digest(evidence)!=expected or type(evidence) is not dict:
        return "INVALID"
    if (evidence.get("scope")!=SCOPE or evidence.get("count")!=4686
            or evidence.get("reference")!="synthetic.sum.v1"):
        return "INVALID"
    if not inside(t["case"]):
        return "OUTSIDE"
    if t["approved_capabilities"]!=["scratch-write"]:
        return "GRANT"
    if digest(transform.contract(t))!=evidence["contract"]:
        return "CONTRACT"
    try:
        result,meta = transform.run(t,automatic=True,expected_plan=evidence["plan"])
    except storage.RouteHold:
        return "STALE"
    assert meta["route"]=="L2" and meta["model_calls"]==0
    return result["value"]


def child():
    expected = sys.stdin.readline().strip()
    raw = Path("checked.json").read_bytes()
    result = [scoped(task(x),raw,expected) for x in (SAMPLE,dict(items=[1]*6,offset=1),
              dict(items=[23,2,8],offset=16),dict(items=[1],offset=3))]
    print(json.dumps(result))


def restart(expected):
    proc = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"read"],
                          input=expected.encode(),capture_output=True,timeout=20,check=True)
    return json.loads(proc.stdout)


def run():
    with TemporaryDirectory() as tmp,chdir(tmp):
        key,v1 = install()
        evidence = certify()
        checksum = digest(evidence)
        file = Path("checked.json")
        raw = canonical(evidence).encode()
        file.write_bytes(raw)
        assert restart(checksum)==[3,"OUTSIDE",33,"OUTSIDE"]
        t = task(SAMPLE)
        assert scoped(dict(t,approved_capabilities=[]),raw,checksum)=="GRANT"
        changed = task(SAMPLE)
        changed["objective"]=changed["requirements"][0]["text"]="another formula"
        assert scoped(changed,raw,checksum)=="CONTRACT"
        file.write_bytes(canonical(dict(evidence,count=0)).encode())
        assert restart(checksum)==["INVALID"]*4
        file.write_bytes(raw)
        install()
        stale = ["STALE","OUTSIDE","STALE","OUTSIDE"]
        assert restart(checksum)==stale
        registry.change(key,1,"rollback","synthetic")
        assert restart(checksum)==stale
        fresh = certify()
        assert digest(fresh)!=checksum
        file.write_bytes(canonical(fresh).encode())
        assert restart(digest(fresh))==[3,"OUTSIDE",33,"OUTSIDE"]
        registry.change(key,1,"revoke","synthetic")
        assert restart(digest(fresh))==stale
        print("LAB_RESULT "+json.dumps(dict(method="persisted_scope",tested=26,missed=0,
              restarts=6,domain=4686,activations=[evidence["plan"]["activation"],
              fresh["plan"]["activation"]]),sort_keys=True))


if __name__=="__main__" and sys.argv[1:]==["read"]:
    child()
