"""End-to-end registry activation, replacement, rollback and revocation."""
from contextlib import chdir
from tempfile import TemporaryDirectory
import json
from axi import transform,registry,storage
from axz_p36 import task, INITIAL
from axz_p37 import GUARDS
from axz_p38 import inside


def install():
    source = task(INITIAL[0])
    training = [[x,sum(x["items"])] for x in INITIAL+GUARDS]
    proposal = transform.induce(source,training)
    assert proposal["status"]=="PROPOSED"
    assert transform.induce(source,training,approve="stale")["status"]=="HOLD"
    draft = transform.induce(source,training,approve=proposal["evidence"])
    key,ver = draft["node"],draft["version"]
    probes = [[dict(items=[i,0],offset=1),i] for i in (1,2,8)]
    assert registry.verify(key,ver,probes)["state"]=="validated"
    registry.change(key,ver,"promote","synthetic")
    return key,ver


def pin(t):
    return transform.retry_plan(*transform.lookup(t,automatic=True))


def attempt(t,pinned):
    if not inside(t["case"]):
        return "OUTSIDE"
    try:
        value,details = transform.run(t,automatic=True,expected_plan=pinned)
    except storage.RouteHold as exc:
        assert str(exc)=="retry_plan_changed"
        return "STALE"
    assert details["route"]=="L2" and details["model_calls"]==0
    return value["value"]


def run():
    with TemporaryDirectory() as tmp,chdir(tmp):
        t = task(dict(items=[8,1],offset=2))
        node,v1 = install()
        p1 = pin(t)
        assert v1==1 and attempt(t,p1)==9
        outside = task(dict(items=[1]*6,offset=2))
        assert attempt(outside,p1)=="OUTSIDE"
        direct,_ = transform.run(outside,automatic=True)
        assert direct["value"]==6
        key,v2 = install()
        p2 = pin(t)
        assert key==node and v2==2 and attempt(t,p1)=="STALE" and attempt(t,p2)==9
        registry.change(node,1,"rollback","synthetic")
        back = pin(t)
        assert back["digest"]==p1["digest"] and back["activation"]!=p1["activation"]
        assert attempt(t,p1)==attempt(t,p2)=="STALE" and attempt(t,back)==9
        registry.change(node,1,"revoke","synthetic")
        assert pin(t) is None and attempt(t,back)=="STALE"
        print("LAB_RESULT "+json.dumps(dict(method="registered",tested=8,missed=0,
              valid=3,stale=4,outside=1,plain_outside=direct["value"],
              epochs=[x["activation"] for x in (p1,p2,back)]),sort_keys=True))
