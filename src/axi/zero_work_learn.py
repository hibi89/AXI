"""Counterexample-guided induction over finite partitions of the observed schema.

The learner receives test features and synthetic membership queries. The
proposal never supplies the reference answer. No code from a model is run.
"""
from itertools import product
import operator
from .zero_work_schema import MAX_VALUE, need, Hold, equal
from .zero_work_batch import middle,alternate_middle,batch,batch_probes,probe

LIMIT = 4096
MODES = ("count", "sum", "distinct", "min", "max", "list", "median")
GROUPS = ("all", "any", "exclude")
OPS = {"=":operator.eq, "!=":operator.ne, ">":operator.gt, ">=":operator.ge, "<":operator.lt, "<=":operator.le}


def candidate(raw, schema):
    """Normalize a suggested rule, ignoring a redundant column on row counts."""
    need(type(raw) is dict and set(raw)=={"mode","target",*GROUPS},"candidate")
    kind,key=raw["mode"],raw["target"]
    need(type(kind) is str and kind in MODES and type(key) is str,"candidate")
    if kind=="count" or (kind=="list" and not key):
        need(not key or key in schema,"candidate")
        key=""
    else:
        need(key in schema and (kind in ("distinct","list") or schema[key]["type"]=="int"),"candidate")
    rule=dict(mode=kind,target=key)
    for group in GROUPS:
        entries=raw[group]
        need(type(entries) is list and len(entries)<=9,"candidate")
        checks=[]
        for item in entries:
            need(type(item) is list and len(item)==3,"candidate")
            field,op,x=item
            need(type(field) is str and field in schema and type(op) is str and op in OPS,"candidate")
            if type(x) is str and x.startswith("$"):
                need(x[1:] in schema and x[1:]!=field and schema[field]["type"]=="int" and
                     schema[field]==schema[x[1:]],"candidate")
            elif schema[field]["type"]=="int":
                if type(x) is str and len(x)<=10 and x.isascii() and x.isdigit():
                    x=int(x)
                need(type(x) is int and 0<=x<=MAX_VALUE,"candidate")
            else:
                need(type(x) is str and 1<=len(x)<=48 and x.isprintable() and op in ("=","!="),"candidate")
            checks.append([field,op,x])
        rule[group]=checks
    need(sum(len(rule[g]) for g in GROUPS)<=9, "candidate")
    return rule


def resolve_value(x,row):
    return row[x[1:]] if type(x) is str and x.startswith("$") else x


def matches(rule, row):
    def check(item):
        field,op,x=item
        return OPS[op](row[field],resolve_value(x,row))
    return (all(map(check,rule["all"])) and (not rule["any"] or any(map(check,rule["any"])))
            and not any(map(check,rule["exclude"])))


def grounded(fact,row):
    """Interpret a surface constraint through range endpoints or a singleton."""
    x,n,k=row[fact["field"]],fact["value"],fact["op"]
    n=resolve_value(n,row)
    if k in ("eq","ne"):
        return (x==n) != (k=="ne")
    if k in ("le","lt"):
        return x <= n-int(k=="lt")
    need(k in ("ge","gt"),"unverified")
    return x >= n+int(k=="gt")


def admissible(guide,row):
    alternatives=[]
    for fact in guide["facts"]:
        present=grounded(fact,row)
        if fact["group"]=="any":
            alternatives.append(present)
        elif present==(fact["group"]=="exclude"):
            return False
    return not alternatives or True in alternatives


def reduce_rows(mode,key,rows,indices):
    """Execute an aggregation with zero-based indices."""
    if mode=="list":
        return [rows[i][key] if key else i+1 for i in indices]
    if mode=="count":
        return len(indices)
    values=[rows[i][key] for i in indices]
    if mode=="distinct":
        return len(set(values))
    if mode=="sum":
        return sum(values)
    if mode=="median":
        return middle(values)
    if not values:
        return None
    return (min if mode=="min" else max)(values)


def reference(mode,key,rows,indices):
    """Fold selected records one at a time instead of calling the reducer."""
    if mode=="median":
        return alternate_middle([rows[i][key] for i in indices])
    seen={}
    result=None
    if mode in ("count","sum","distinct"):
        result=0
    if mode=="list":
        result=[]
    for i in indices:
        if mode=="list":
            result.append(rows[i][key] if key else i+1)
        elif mode=="count":
            result+=1
        elif mode=="distinct":
            x=rows[i][key]
            if x not in seen:
                seen[x]=True
                result+=1
        elif mode=="sum":
            result+=rows[i][key]
        else:
            value=rows[i][key]
            if result is None or (value<result if mode=="min" else value>result):
                result=value
    return result


def first_answer(rule,rows):
    selected=[i for i,r in enumerate(rows) if matches(rule,r)]
    value=reduce_rows(rule["mode"],rule["target"],rows,selected)
    return dict(value=value,selected=[i+1 for i in selected])


def partition(guide,schema,draft=None,examples=None):
    """For every tested predicate, the truth value is constant between cuts."""
    cuts={name:set() for name in schema}
    coupled=set()

    def add(k,value):
        if type(value) is str and value.startswith("$"):
            coupled.update((k,value[1:]))
        else:
            cuts[k].add(value)
    for claim in guide["facts"]:
        add(claim["field"],claim["value"])
    plan=guide.get("plan",{})
    if plan.get("op")=="scale":
        add(plan["gate"]["field"],plan["gate"]["value"])
    if draft:
        for group in GROUPS:
            for key,op,v in draft[group]:
                add(key,v)
    # At most |coupled| ordered values suffice to realize the weak order
    # within any interval between consecutive constants.
    boundaries=sorted({0,MAX_VALUE}|{n for k in coupled for n in cuts[k]})
    representative=set(boundaries)
    for lo,hi in zip(boundaries,boundaries[1:]):
        representative.update(range(lo+1,min(hi,lo+len(coupled)+1)))
    samples=[]
    total=1
    for j,(key,values) in enumerate(cuts.items()):
        if key in coupled:
            choices=representative
        elif schema[key]["type"]=="int":
            choices={j+1} if not values else {0, MAX_VALUE}
            for x in values:
                choices.update(i for i in (x-1,x,x+1) if 0<=i<=MAX_VALUE)
        else:
            other="기타"
            while other in values:
                other+="X"
            if examples:
                other=next((x for x in examples[key] if x not in values),other)
            choices=values|{other}
        total*=len(choices)
        need(total<=LIMIT,"budget")
        samples.append(sorted(choices))
    rows=[dict(zip(schema,comb)) for comb in product(*samples)]
    return rows


def features(guide):
    """Expose constants to the learner, withholding direction, sign and connectives."""
    tests=[]
    for item in guide["facts"]:
        k,x=item["field"],item["value"]
        for op in (("=","<","<=") if type(x) is int or x.startswith("$") else ("=",)):
            if [k,op,x] not in tests:
                tests.append([k,op,x])
    return tests


def vector(tests,row):
    return tuple(OPS[op](row[key],resolve_value(value,row)) for key,op,value in tests)


def grow(memory, columns):
    """Choose a compact separating tree from counterexamples only."""
    labels=list(memory.values())
    if all(y==labels[0] for y in labels):
        return labels[0]
    best=None
    for index in columns:
        p=sorted({v[index] for v in memory})
        if len(p)<2:
            continue
        halves=tuple({v:y for v,y in memory.items() if v[index]==bit} for bit in (False,True))
        cost=sum(min(sum(part.values()),len(part)-sum(part.values())) for part in halves)
        score=(cost,abs(len(halves[0])-len(halves[1])),index)
        if best is None or score<best[0]:
            best=(score,halves)
    need(best is not None,"unverified")
    (_,_,index),halves=best
    rest=[j for j in columns if j!=index]
    return [index,*(grow(part,rest) for part in halves)]


def classify(tree,bits):
    while type(tree) is list:
        tree=tree[1+int(bits[tree[0]])]
    return tree


def induce(guide,points,truth,initial=None):
    gates=features(guide)
    bits=[vector(gates,r) for r in points]
    state={}
    trace=[]
    tree=True
    # Warm-start only with a *refuted* row, never the draft's labels.
    if initial is not None:
        state[bits[initial]]=truth[initial]
        tree=truth[initial]
    for iteration in range(97):
        for j,(x,y) in enumerate(zip(bits,truth)):
            got=classify(tree,x)
            if got!=y:
                need(x not in state and iteration<96,"budget")
                state[x]=y
                trace.append(dict(row=points[j],predicted=got,required=y))
                tree=grow(state,list(range(len(gates))))
                break
        else:
            return dict(gates=gates,tree=tree),trace
    raise Hold("budget")

def action_witness(guide,schema,draft,good):
    """Find a counterexample to a wrong aggregation, including duplicated rows."""
    target=(guide["mode"],guide["target"])
    suggested=(draft["mode"],draft["target"])
    if target==suggested:
        return None
    base=good[0]
    probes=[base]
    for j,key in enumerate(schema):
        if key not in (target[1],suggested[1]):
            continue
        for v in ((2+j,7+j) if schema[key]["type"]=="int" else ("다른값","보조값")):
            alt={**base,key:v}
            if admissible(guide,alt):
                probes.append(alt)
    for row in good:
        if len(probes)>15:
            break
        if any(row[k]!=base[k] for k in (target[1],suggested[1]) if k):
            probes.append(row)
    for r in probes:
        for batch in ([r],[r,r],[base,r],[r,r,base]):
            indices=list(range(len(batch)))
            expected=reference(*target,batch,indices)
            found=reduce_rows(*suggested,batch,indices)
            if not equal(found,expected):
                return dict(kind="aggregation",rows=batch,predicted=found,required=expected)
    return None


def compile_rules(guide,schema,raw=None,examples=None):
    """Cross-examine a draft, then synthesize and check a decision tree."""
    draft=None
    review="absent"
    if raw is not None:
        try:
            draft=candidate(raw,schema)
            review="consistent"
        except Hold:
            review="invalid"
    points=partition(guide,schema,examples=examples)
    truth=[admissible(guide,r) for r in points]
    need(any(truth),"contradiction")
    need(not guide["facts"] or not all(truth) or len(guide["facts"])==1,"logical")
    tests=batch_probes(guide,schema,examples,[r for r,ok in zip(points,truth) if ok])
    probe(guide,tests)
    witness=None
    anchor=None
    compared=0
    if draft is not None:
        try:
            trial=partition(guide,schema,draft,examples)
        except Hold:
            trial=[]
            review="too_large"
        compared=len(trial)
        for row in ([] if guide.get("plan",{}).get("op")=="trim" else trial):
            pred,required=matches(draft,row),admissible(guide,row)
            if pred!=required:
                witness=dict(kind="selection",row=row,predicted=pred,required=required)
                gates=features(guide)
                fingerprint=vector(gates,row)
                anchor=next(i for i,r in enumerate(points) if vector(gates,r)==fingerprint)
                break
        if trial and witness is None:
            if tests:
                witness=probe(guide,tests,draft)
            else:
                witness=action_witness(guide,schema,draft,[r for r in trial if admissible(guide,r)])
            if witness is None and ("plan" in guide or (guide["mode"],guide["target"])!=(draft["mode"],draft["target"])):
                review="different_intent"
        if witness:
            review="refuted"
    program,changes=induce(guide,points,truth,anchor)
    yes=truth.index(True)
    positive=points[yes]
    need(admissible(guide,positive),"unverified")
    if witness and witness["kind"]=="selection":
        need(classify(program["tree"],vector(program["gates"],witness["row"]))==witness["required"],"unverified")
    return dict(program=program,checks=len(points),batch_checks=len(tests),compared=compared,decision=review,
                proposal=draft,counterexample=witness,refinements=len(changes),steps=changes[:4],
                positive=positive,negative=points[truth.index(False)] if not all(truth) else None)


def execute(guide,program,rows):
    """Always recheck every selected and every rejected row on reuse."""
    actual=[i for i,r in enumerate(rows) if classify(program["tree"],vector(program["gates"],r))]
    expected=[i for i,r in enumerate(rows) if admissible(guide,r)]
    need(actual==expected,"unverified")
    value,selected=batch(guide,rows,actual)
    need(value is not None,"empty")
    need(equal([value,selected],batch(guide,rows,expected,True)),"unverified")
    return dict(value=value,selected=[i+1 for i in selected])
