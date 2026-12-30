"""Public, development-only author checks, separate from backend40 grading inputs."""
from axi.task import digest
from axz_p36 import task


def examples():
    values = {
        "stock-reservation":[(dict(stock=43,units=u),43-u if 0<u<=43 else None)
                             for u in (7,-2,0,1,42,43,44,220)],
        "customer-create":[(dict(email=s,emails=["first@example.invalid","b@example.invalid"]),v)
                            for s,v in [(" First@example.invalid ",409),("b@example.invalid",409),
                                        (" c@example.invalid ",201),("B@example.INVALID",409),
                                        ("fi rst@example.invalid",201),("",201)]],
        "version-patch":[(dict(expected=e,revision=57,record={"a":8,"c":1},patch=p),
                          dict({"a":8,"c":1},**p) if e==57 else None)
                         for e in (57,58) for p in ({"b":3},{"a":0},{})],
        "invoice":[(dict(lines=[dict(qty=q,price=p) for q,p in lines]),sum(q*p for q,p in lines))
                   for lines in ([(11,32)],[(8,9),(1,72)],[(4,27),(0,4),(11,32)],[(43,0)],[(1,1),(1,1)])],
        "indexed-lookup":[(dict(catalog={"abc":0,"def":31},sku=key,fallback=n),
                           {"abc":0,"def":31}.get(key,n))
                          for key in ("abc","def","ghi") for n in (91,34)],
        "required-fields":[(dict(required=["first","next","last"],body=b),
                            [k for k in ("first","next","last") if b.get(k) is None])
                           for b in ({},{"first":0},{"next":None},{"last":""},
                                     {"first":False,"next":0,"last":1},{"other":1,"first":None})],
        "session":[(dict(start=72,expiry=132,now=n,disabled=d),not d and 72<=n<132)
                   for d in (False,True) for n in (78,71,72,90,131,132)],
        "payment-kind":[(dict(due=593,paid=n),"short" if n<593 else "exact" if n==593 else "over")
                        for n in (72,0,592,593,594,813)],
        "plan-quota":[(dict(used=17,cost=n,limit=42),
                       "invalid" if n<0 else "allowed" if n<=25 else "blocked")
                      for n in (3,-1,0,24,25,26,42)],
        "refund":[(dict(ledger=ls),sum(-v for v in ls if v<0))
                  for ls in ([-33],[99,72],[-83,-3,1],[0,0,0],[-4,1,-5,8],[33,-72])]
    }
    return {key:[[args,value] for args,value in rows] for key,rows in values.items()}


def disjoint(tasks,oracle):
    data = examples()
    assert set(data)<{t["id"] for t in tasks if t["split"]=="development"}
    for key,rows in data.items():
        seen = {digest(x) for x,_ in rows}
        assert len(seen)==len(rows)>=4
        assert not seen.intersection(digest(x) for x,_ in oracle[key]),key
    return data


def spec(t,case):
    obj = task(case)
    obj.update(objective=t["request"])
    obj["requirements"][0]["text"] = t["request"]
    return obj

def run():
    from axz_p64 import dataset,emit
    from axi.transform import contract
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    for t in tasks:
        if t["id"] not in checks:
            continue
        rows = checks[t["id"]]
        keys = {contract(spec(t,x))[0] for x,y in rows}
        assert len(keys)==1 and len({digest(y) for _,y in rows[1:]})>=2
        assert all(sorted(t["inputs"])==sorted(x) for x,y in rows)
    emit(method="independent_inputs",tested=len(checks),missed=0,
         total=sum(map(len,checks.values())),digest=digest(checks),requests=a,oracle=b)
