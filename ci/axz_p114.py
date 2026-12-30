"""Agreement is not correctness. Vary the unseen query pool and count false acceptance."""
from random import Random
from collections import Counter
from itertools import product
from axz_p109 import checked,emit,fitness,digest
from discovery_edits import search
from discovery_corpus import properties,transfer
from discovery_questions import refine,ask,Program,predict,canonical

SEEDS = 48


def diversify(xs):
    # Greedy maximum separation under type-aware observable input features.
    def size(v):
        return len(v) if type(v) in (list,str) else v
    def features(x):
        vs = [size(v) for v in x.values()]
        mask = {(i,s) for i,s in enumerate(vs)}
        mask.update((i,j,(a>b)-(a<b)) for i,a in enumerate(vs) for j,b in enumerate(vs) if i<j)
        mask.update((i,"empty") for i,a in enumerate(vs) if a==0)
        return mask
    sets = [features(x) for x in xs]
    chosen = []
    covered = set()
    for _ in range(4):
        i = max((i for i in range(len(xs)) if i not in chosen),key=lambda j:len(sets[j]-covered))
        chosen.append(i)
        covered |= sets[i]
    return [xs[i] for i in chosen]


def collect(t,tests,domains,fn):
    exclude = {digest(x) for x,y in t["examples"]+tests}
    all_x = []
    for values in product(*domains):
        x = dict(zip(t["inputs"],values))
        h = digest(x)
        if h not in exclude:
            all_x.append(x)
            exclude.add(h)
    exprs = [e for _,e in search(t,True)[1]]
    passing = {e:fitness(e,tests)==len(tests) for e in exprs}
    cases = []
    for seed in range(SEEDS):
        xs = Random(11401+seed).sample(all_x,32)
        y = lambda x:fn(*(x[n] for n in t["inputs"]))
        split = ask(exprs,xs)
        diverse = diversify(xs)
        table = {"none":[],"split_only":[] if split is None else [xs[split]],
                 "random1":xs[:1],"random2":xs[:2],"random4":xs[:4],
                 "diverse1":diverse[:1],"diverse2":diverse[:2],"diverse4":diverse,
                 "split_plus":([xs[split]] if split is not None else [])+
                              [x for x in diverse if split is None or x!=xs[split]][:1]}
        for name,queries in table.items():
            held,answers = refine(exprs,queries,y,len(queries),"random")
            outcome = "hold" if not held else "pass" if passing[held[0]] else "wrong"
            cases.append((name,outcome,len(answers)))
    return cases


def run():
    data = {}
    for group,creator in (("properties",properties),("transfer",transfer)):
        packets,judge = checked(group)
        for (key,t),source in zip(packets,creator()):
            assert key==source[0]
            data[key] = collect(t,judge[key],source[-2],source[-1])
    for name in sorted(set(r[0] for d in data.values() for r in d)):
        counts,errors = Counter(),Counter()
        q = 0
        for project,rows in data.items():
            for method,outcome,n in rows:
                if method==name:
                    counts[outcome]+=1
                    q+=n
                    if outcome=="wrong":
                        errors[project]+=1
        assert sum(counts.values())==24*SEEDS
        emit(method=name,tested=24*SEEDS,missed=counts["wrong"],held=counts["hold"],
             passed=counts["pass"],queries=q,failures=errors,pools=SEEDS)
