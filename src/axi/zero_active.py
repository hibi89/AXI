"""Black-box reconstruction from yes/no queries in a bounded, additive world.

The learner receives only the axis count and a monotone feasibility predicate.
Coordinates above 12, the text, source costs and test labels stay out of search.
"""
from functools import lru_cache

BOUND=12
MAX_MINIMA=80
MAX_CALLS=2500


class OutsideBudget(ValueError):
    pass


def below(x,y):
    return all(a<=b for a,b in zip(x,y,strict=True))


def minima(n,possible):
    """Find the minimal positive antichain of an upward-closed subset of a box."""
    if not 1<=n<=4:
        raise OutsideBudget()
    tested={}
    def ask(x):
        if x not in tested:
            if len(tested)>=MAX_CALLS:
                raise OutsideBudget()
            v=possible(x)
            if type(v) is not bool:
                raise OutsideBudget()
            tested[x]=v
        return tested[x]

    work={(BOUND,)*n}
    positive=[]
    while work:
        top=max(work)
        if not ask(top):
            work.remove(top)
            continue
        x=list(top)
        for i,available in enumerate(x):
            lo,hi=-1,available
            while lo+1<hi:
                x[i]=(lo+hi)//2
                if ask(tuple(x)):
                    hi=x[i]
                else:
                    lo=x[i]
            x[i]=hi
        minimal=tuple(x)
        if sum(x)>BOUND or not any(x) or len(positive)>=MAX_MINIMA:
            raise OutsideBudget()
        positive.append(minimal)
        # Delete the entire upward cone of the discovered minimum. The remainder
        # is the union of boxes with one coordinate strictly below this minimum.
        next_boxes=set()
        for box in work:
            if not below(minimal,box):
                next_boxes.add(box)
            else:
                for j,v in enumerate(minimal):
                    if v:
                        next_boxes.add(box[:j]+(v-1,)+box[j+1:])
        work={x for x in next_boxes if not any(x!=y and below(x,y) for y in next_boxes)}
    return sorted(positive),len(tested)


def recover(n,possible):
    """Infer nonnegative slot multiplicities, or two whole alternative vectors."""
    try:
        vectors,calls=minima(n,possible)
    except OutsideBudget:
        return None
    if not vectors:
        return None
    program=dict(queries=calls,minima=len(vectors))
    groups={}
    for mask in range(1,1<<n):
        ids=[i for i in range(n) if mask & (1<<i)]
        amount=min(sum(row[i] for i in ids) for row in vectors)
        forced=sum(q for s,q in groups.items() if not s & ~mask)
        if amount<forced:
            break
        if amount>forced:
            groups[mask]=amount-forced
    else:
        # The inferred slot model must reproduce the entire one-unit frontier.
        support={(0,)*n}
        for mask,q in groups.items():
            for _ in range(q):
                support={tuple(val+int(i==j) for i,val in enumerate(row))
                         for j in range(n) if mask & (1<<j) for row in support}
                if len(support)>MAX_MINIMA:
                    break
            if len(support)>MAX_MINIMA:
                break
        if sorted(support)==vectors and groups:
            return dict(program,kind="slots",rows=[list(item) for item in groups.items()])
    if len(vectors)==2:
        return dict(program,kind="recipes",rows=[list(v) for v in vectors])
    return None


def membership(plan):
    """One production run by direct consumption, independent of the optimizer."""
    n=len(plan.names)
    steps=[s for s,q in plan.slots for _ in range(q)] if sum(q for s,q in plan.slots)<=BOUND else []
    if not (1<=n<=4 and (steps or plan.recipes)) or any(sum(v)>BOUND for v in plan.recipes):
        raise OutsideBudget()
    steps.sort(key=int.bit_count)

    @lru_cache(32768)
    def consume(j,x):
        if j==len(steps):
            return True
        for i,v in enumerate(x):
            if v and steps[j] & (1<<i) and consume(j+1,x[:i]+(v-1,)+x[i+1:]):
                return True
        return False

    def ask(x):
        if len(x)!=n or any(type(v) is not int or v<0 or v>BOUND for v in x):
            raise OutsideBudget()
        if plan.recipes:
            return any(below(row,x) for row in plan.recipes)
        return consume(0,x)
    return ask


def predict(program,x):
    """Execute the recovered data without requiring the source plan or a text."""
    n=len(x)
    if program["kind"]=="slots":
        groups=program["rows"]
        value=sum(x)
        for subset in range(1,1<<n):
            qty=sum(q for s,q in groups if not s & ~subset)
            if qty:
                value=min(value,sum(v for i,v in enumerate(x) if (1<<i)&subset)//qty)
        return value
    if program["kind"]!="recipes":
        raise OutsideBudget()
    first,second=program["rows"]
    lo,hi=0,sum(x)+1
    while hi-lo>1:
        k=(lo+hi)//2
        lower,upper=0,k
        for a,b,have in zip(first,second,x,strict=True):
            if a==b:
                if have<a*k:
                    upper=-1
                    break
            elif a>b:
                upper=min(upper,(have-b*k)//(a-b))
            else:
                lower=max(lower,k-(have-a*k)//(b-a))
        if lower<=upper:
            lo=k
        else:
            hi=k
    return lo


def learn(plan,checked,trace=None):
    if not checked:
        return None
    try:
        probe=membership(plan)
        def ask(x):
            result=probe(x)
            if trace is not None:
                trace.append(x)
            return result
        result=recover(len(plan.names),ask)
    except OutsideBudget:
        return None
    if not result or any(predict(result,x)!=y for x,y in checked):
        return None
    return result
