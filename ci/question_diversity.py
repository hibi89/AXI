"""Measure the effect of replacing just the identical-label question selection policy."""
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import question_transfer as transfer
import label_study as study

SEED = "a4bd4a6f9b42fb8bbd454fb60bb5363b8700ec6e"


def varied(transform, original):
    def preview(task, examples, approve=None):
        result = original(task,examples,approve)
        if (result.get("reason") != "insufficient_examples" or not result.get("matches")
                or len(examples)>=32 or len({y for _,y in examples})!=1):
            return result
        result.pop("next_input",None)
        expressions = [study.expression(rule) for rule in range(12)]
        programs = [transform.Program(expr) for expr in expressions]
        valid = [p for p in programs if not transform.score(p,examples)[1]]
        assert len(valid)==result["matches"]
        best = (0,0)
        for seq in ([1],[2,3],[],[0],[3,1,2]):
            for n in (1,2,0,4,7):
                case = dict(prices=seq,discount=n)
                if case in [x for x,y in examples]:
                    continue
                values = [p.run(case) for p in valid]
                rank = (sum(v!=examples[0][1] for v in values),len(set(values)))
                if rank[0] and rank>best:
                    best = rank
                    result["next_input"] = case
        return result
    return preview


def evaluate(transform):
    for split, seed in (("base",None),("previous",transfer.SEED),("fresh",SEED)):
        if seed is None:
            rows = [x["A"] for x in study.study(transform,"A")]
        else:
            transfer.SEED = seed
            rows = [study.ask(transform,[study.pair(rule,x,y) for x,y in group],rule,"A")
                    for group in transfer.profiles() for rule in range(12)]
        vector = [x["answers"] if x["outcome"]=="correct" else 3 if x["outcome"]=="hold" else 4 for x in rows]
        yield dict(split=split,rows=vector,counts=[vector.count(i) for i in range(5)],
                   cost=sum(min(i,2) for i in vector),digest=study.sha(rows))


def main():
    assert sys.flags.optimize == 0
    source = transfer.CURRENT
    assert hashlib.sha256(source.read_bytes()).hexdigest()==transfer.CURRENT_HASH
    with TemporaryDirectory() as tmp,chdir(tmp),zipfile.ZipFile(source) as z:
        for name in ("axi.pyz","fixtures/cart.json"):
            z.extract(name)
        sys.addaudithook(study.offline)
        sys.path.insert(0,str(Path("axi.pyz").resolve()))
        from axi import transform,model
        model.Ollama.generate = lambda *a,**kw:sys.exit(97)
        assert str(transform.__file__).startswith(sys.path[0])
        old_seed = transfer.SEED
        for arm in ("D","E"):
            transfer.SEED = old_seed
            if arm=="E":
                transform.induce = varied(transform,transform.induce)
            for data in evaluate(transform):
                print("DIVERSITY",json.dumps(dict(data,arm=arm)),flush=True)
        assert not Path(".axi").exists()


if __name__=="__main__":
    main()
