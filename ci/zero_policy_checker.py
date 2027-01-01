"""Independent finite-world checker. No calls to the AX ZERO interpreter."""

from itertools import product

def check_proof(answer,names,truth,question,interpretation):
    """The gold function returns one boolean per original clause.
    Names are aligned only to translate the displayed evidence back to the
    obligation author's notation. No extracted terms determine a grade.
    """
    a=answer["audit"]
    assert len(names)==len(set(names)) and set(names)==set(answer["atoms"])
    locations=[answer["atoms"].index(label) for label in names]
    q=answer["query"]
    def decode(world):
        assert len(world)==len(names)
        assert all(type(m) is int and abs(m)==i for i,m in enumerate(world,1))
        return tuple(world[i]>0 for i in locations)
    table={w:truth(*w) for w in product((False,True),repeat=len(names))}
    ok={w for w,v in table.items() if all(v)}
    assert all((w[locations.index(abs(q)-1)]==(q>0))==question(*w) for w in table)
    assert len(answer["facts"])==len(next(iter(table.values())))
    yes={w for w in ok if question(*w)}
    no=ok-yes
    expected="UNKNOWN" if yes and no else "YES" if yes else "NO" if no else "CONFLICT"
    assert expected==interpretation==a["verdict"]
    assert a["checks"]==len(table) and a["remaining"]==len(ok)
    assert len(yes)==a["yes"] and len(no)==a["no"]
    assert (answer.get("value")==expected and answer["status"]=="SOLVED") if expected in ("YES","NO") else (
            answer["status"]=="HOLD" and "value" not in answer)
    remaining=set(table)
    for step in a["steps"]:
        w=decode(step["world"])
        j=step["clause"]-1
        assert w in remaining and j>=0 and not table[w][j]
        remaining={v for v in remaining if table[v][j]}
        assert len(remaining)==step["left"]
    assert remaining==ok
    assert len(a["examples"])==bool(yes)+bool(no)
    for row,group in zip(a["examples"],[v for v in (yes,no) if v],strict=True):
        value=decode(row)
        assert value in group and sum(value)==min(map(sum,group))
    opposite={w for w in table if expected=="CONFLICT" or (expected=="YES")!=question(*w)}
    core=[i-1 for i in a["core"]]
    def possible(indices):
        return {w for w in opposite if all(table[w][i] for i in indices)}
    if expected!="UNKNOWN":
        assert core and not possible(core)
        assert len(core)==len(set(core))==len(a["necessary"])
        for i,witness in zip(core,a["necessary"],strict=True):
            assert witness["clause"]-1==i
            assert decode(witness["world"]) in possible(set(core)-{i})
    else:
        assert not core and not a["necessary"]
    drafted=a["proposal"]
    opposed={"YES":no,"NO":yes,"CONFLICT":ok}
    if opposed.get(drafted):
        assert a["decision"]=="refuted"
        trial=decode(a["counterexample"])
        assert trial in opposed[drafted] and sum(trial)==min(map(sum,opposed[drafted]))
    else:
        assert a["counterexample"] is None
        if drafted:
            assert a["decision"]==("consistent" if drafted==expected else "disproved_by_exhaustion")
    options={}
    if expected=="UNKNOWN":
        for col in range(len(names)):
            if locations[col]+1==abs(q):continue
            left={w for w in ok if w[col]}
            right=ok-left
            if not left or not right:continue
            loss=sum(len(g) for g in (left,right) if g&yes and g&no)
            if loss<len(ok):
                options[locations[col]+1]=(loss,max(len(left),len(right)),left,right)
    follow=a["clarify"]
    assert bool(follow)==bool(options)
    if follow:
        key=follow[0]["literal"]
        assert key>0 and follow[1]["literal"]==-key
        winner=options[key]
        assert winner[:2]==min(v[:2] for v in options.values())
        for branch,subset in zip(follow,winner[2:],strict=True):
            assert branch["yes"]==len(subset&yes) and branch["no"]==len(subset&no)
    return len(a["steps"]),len(core)
