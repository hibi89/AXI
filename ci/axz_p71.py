"""Temporary operator-supplied development library, no production approval."""
from contextlib import chdir
from tempfile import TemporaryDirectory
from time import monotonic
from axi import arms,storage,registry,backend40 as bench
from axi.__main__ import solve
from axi.task import digest
from axz_p64 import dataset,emit
from axz_p66 import spec,disjoint
from axz_p69 import fit


def establish(tasks,checks):
    records = {}
    for t in tasks:
        key = t["id"]
        if key not in checks:
            continue
        assert t["split"]=="development"
        start = monotonic()
        data = checks[key]
        raw,valid = fit(data)
        expr = valid[0]
        obj = spec(t,data[0][0])
        rid = storage.submit(obj)
        storage.execute(rid,lambda x:solve(x,supplied=dict(expression=expr)))
        draft = registry.extract(rid)
        node,v = draft["node"],draft["version"]
        assert registry.verify(node,v,data[1:])["state"]=="validated"
        registry.change(node,v,"promote","synthetic lab only")
        records[key] = [node,v,digest(expr),round((monotonic()-start)*1000,2)]
    return records


def run():
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    with TemporaryDirectory() as tmp,chdir(tmp):
        records = establish(tasks,checks)
        entries = arms.freeze(tasks)
        assert len(entries)==len(records)==10
        assert {t["id"] for t in tasks if arms.find(t,entries)}==set(checks)
        cache = {}
        for arm in ["B3","B4","B5","B5"]:
            rows = [bench.measure(t,oracle[t["id"]],"replay",{},None,arm,None,entries,cache)
                    for t in tasks if t["id"] in checks]
            emit(method=arm+"_"+str(rows[0]["route"]),tested=len(rows),
                 missed=sum(x["status"]!="PASS" for x in rows),
                 rows=[[x["id"],x["route"],x["status"],x["errors"][:1],x["wall_ns"]] for x in rows],
                 setup_ms=sum(v[-1] for v in records.values()))
            assert all(x["status"]=="PASS" and x["candidate_hash"]==records[x["id"]][2] for x in rows)
        for key in checks:
            node,v,*_ = records[key]
            registry.change(node,v,"revoke","synthetic end")
        assert not arms.freeze(tasks)
        for t in tasks:
            if t["id"] not in checks:
                continue
            result = bench.measure(t,oracle[t["id"]],"replay",{},None,"B5",None,entries,cache)
            assert result["status"]=="FAILED" and result["candidate_hash"] is None
        emit(method="revoked",tested=len(checks),missed=0)
