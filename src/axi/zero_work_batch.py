"""Cross-check row-spanning operations by two different implementations."""
from .zero_work_schema import need,equal


def middle(values):
    if not values:
        return None
    ordered=sorted(values)
    n=len(values)
    pair=ordered[n//2]+ordered[(n-1)//2]
    return pair//2 if pair%2==0 else pair/2


def alternate_middle(values):
    """Count the two middle ranks via number of observations at most a bound."""
    if not values:
        return None
    def rank(k):
        lo,hi=min(values),max(values)
        while lo<hi:
            m=(lo+hi)//2
            if sum(x<=m for x in values)>k:
                hi=m
            else:
                lo=m+1
        return lo
    n=len(values)
    if n%2:
        return rank(n//2)
    pair=rank(n//2-1)+rank(n//2)
    return pair//2 if pair%2==0 else pair/2


def buckets(key,rows,ids):
    index={}
    for i in ids:
        index.setdefault(rows[i][key],[]).append(i)
    return index


def batch(guide,rows,ids,proof=False):
    """Use ordered sorting versus repeated removal, and map/reduce versus separate folds."""
    from .zero_work_learn import grounded,reduce_rows,reference,OPS,resolve_value
    fold=reference if proof else reduce_rows
    plan=guide.get("plan")
    mode,key=guide["mode"],guide["target"]
    if plan is None:
        return fold(mode,key,rows,ids),ids
    if plan["op"]=="group":
        column=plan["by"]
        if proof:
            values={r[column] for i,r in enumerate(rows) if i in ids}
            groups={v:[i for i in ids if rows[i][column]==v] for v in values}
        else:
            groups=buckets(column,rows,ids)
        return {v:fold(mode,key,rows,order) for v,order in groups.items()},ids
    n=plan["n"]
    if plan["op"]=="scale":
        gate=plan["gate"]
        if proof:
            base=sum(rows[i][key] for i in ids)
            extra=sum(rows[i][key] for i in ids if grounded(gate,rows[i]))
            return base+extra*(n-1),ids
        symbol=dict(eq="=",ne="!=",lt="<",le="<=",gt=">",ge=">=")[gate["op"]]
        result=0
        for i in ids:
            r=rows[i]
            active=OPS[symbol](r[gate["field"]],resolve_value(gate["value"],r))
            result+=r[key]*(n if active else 1)
        return result,ids
    need(plan["op"]=="trim","unverified")
    direction=plan["direction"]
    by=plan["by"]
    if proof:
        values={rows[i][by] for i in ids}
        remaining=ids[:]
        choose=min if direction=="min" else max
        for v in sorted(values):
            for _ in range(n):
                matches=[i for i in remaining if rows[i][by]==v]
                if not matches:
                    break
                remaining.remove(choose(matches,key=lambda i:rows[i][key]))
    else:
        gone=set()
        for group in buckets(by,rows,ids).values():
            ordered=sorted(group,key=lambda i:rows[i][key],reverse=direction=="max")
            gone.update(ordered[:n])
        remaining=[i for i in ids if i not in gone]
    return fold(mode,key,rows,remaining),remaining


def batch_probes(guide,schema,profile,accepted):
    """Simulate duplicates, ties, split groups, reversed order and an off-target value."""
    if "plan" not in guide and guide["mode"]!="median":
        return []
    from .zero_work_learn import admissible
    base=accepted[0]
    plan=guide.get("plan",{})
    key=guide["target"]
    variants=[base]
    if key and schema[key]["type"]=="int":
        for n in (0,2,8,17,19):
            new={**base,key:n}
            if admissible(guide,new):
                variants.append(new)
    if "by" in plan:
        by=plan["by"]
        v=next((x for x in (profile or {}).get(by,[]) if x!=base[by]),"다른그룹")
        for sample in variants[:]:
            new={**sample,by:v}
            if admissible(guide,new):
                variants.append(new)
    for r in (accepted[:3]+accepted[-3:]):
        if r not in variants:
            variants.append(r)
    return [[base],[base,base],variants,list(reversed(variants)),[base]*9+variants,
            [*variants,base,base]]


def probe(guide,tests,draft=None):
    from .zero_work_learn import first_answer
    example=None
    for group in tests:
        ids=list(range(len(group)))
        actual=batch(guide,group,ids)
        wanted=batch(guide,group,ids,True)
        need(equal(actual,wanted),"unverified")
        if draft and example is None:
            earlier=first_answer(draft,group)
            if not equal(earlier["value"],wanted[0]):
                example=dict(kind="aggregation",rows=group,predicted=earlier["value"],required=wanted[0])
    return example
