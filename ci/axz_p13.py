"""Run only byte-matched, explicitly listed synthetic programs in temporary folders."""
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from axz_p12 import propose
from axi.task import digest

SOURCE = """def rollup(청구목록):
    기록 = {}
    for 청구 in 청구목록:
        번호 = 청구['증빙']
        if 번호 in 기록 and 기록[번호] != 청구['금액']:
            return ['HOLD', None, None]
        기록[번호] = 청구['금액']
    return ['OK', sum(기록.values()), len(기록)]
"""

TARGET = """def rollup(청구목록):
    기록 = {}
    for 청구 in 청구목록:
        번호 = (청구['업체'], 청구['증빙'])
        if 번호 in 기록 and 기록[번호] != 청구['금액']:
            return ['HOLD', None, None]
        기록[번호] = 청구['금액']
    return ['OK', sum(기록.values()), len(기록)]
"""
DRIVER = """
import json, sys
print(json.dumps([rollup(group) for group in json.load(sys.stdin)]))
"""
FIELDS = dict(vendor="업체",receipt="증빙",cents="금액")


def execute(source, cases):
    if source not in (SOURCE,TARGET):
        raise ValueError("unreviewed fixture")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"fixed.py"
        path.write_bytes((source+DRIVER).encode())
        process = subprocess.run([sys.executable,"-I","-B","-X","utf8",str(path)],
                 input=json.dumps(cases).encode(),capture_output=True,cwd=tmp,timeout=10,check=True)
        return json.loads(process.stdout)


def expected(rows):
    groups = {}
    for row in rows:
        k = (row["업체"],row["증빙"])
        groups.setdefault(k,set()).add(row["금액"])
    if any(len(amounts)>1 for amounts in groups.values()):
        return ["HOLD",None,None]
    return ["OK",sum(sum(amounts) for amounts in groups.values()),len(groups)]


def dataset():
    rng = random.Random(4813)
    cases = []
    for i in range(128):
        n = rng.randint(1,99999)
        first = {"업체":"가","증빙":str(i),"금액":n}
        second = dict(first,업체="나",금액=n if i%2 else -n)
        rows = [first,second,dict(first),dict(first,증빙="별도",금액=0)]
        if i%4==0:
            rows.append(dict(first,금액=n+1))
        if i%4==1:
            rows.remove(second)
        rng.shuffle(rows)
        cases.append(rows)
    return cases


def run():
    draft = propose(SOURCE,FIELDS)
    assert draft["decision"]=="DRAFT" and draft["source"]==TARGET
    cases = dataset()
    before = execute(SOURCE,cases)
    after = execute(draft["source"],cases)
    oracle = [expected(r) for r in cases]
    assert len(before)==len(after)==len(oracle)==128
    bad = [i for i,y in enumerate(oracle) if before[i]!=y]
    assert len(bad)==64 and after==oracle
    assert all(after[i]==before[i] for i in range(128) if i not in bad)
    print("LAB_RESULT "+json.dumps(dict(method="fixed_replay",tested=128,missed=0,
          failed_before=len(bad),control=64,review=draft["review"],outputs=digest(after),
          witness=[cases[bad[0]],before[bad[0]],after[bad[0]]]),sort_keys=True))
