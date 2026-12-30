"""Verify fixed family outputs, not arbitrary submitted programs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import subprocess
import json
import random
from axz_p27 import preview, fixed
from axz_p30 import FORMS
from axi.task import digest

DRIVER = """
import json,sys
print(json.dumps([reconcile(x) for x in json.load(sys.stdin)]))
"""


def reference(rows):
    buckets = {}
    for row in rows:
        key = (row["shop"],row["ref"])
        buckets.setdefault(key,set()).add(row["minor"])
    if any(len(s)!=1 for s in buckets.values()):
        return ["HOLD",None,None]
    return ["OK",sum(sum(v) for v in buckets.values()),len(buckets)]


def cases():
    rng = random.Random(9731)
    for i in range(192):
        amount = rng.choice([0,-10**12,10**12,rng.randint(-999,999)])
        x = dict(shop="가",ref=str(i),minor=amount)
        y = dict(x,shop="나")
        values = [x,dict(x),y]
        if i%6==0:
            values = []
        elif i%6==1:
            values.append(dict(x,minor=37 if amount!=37 else 38))
        elif i%6==2:
            values.remove(y)
        elif i%6==3:
            y["minor"] = 1 if amount!=1 else 2
        rng.shuffle(values)
        yield values


def replay(family,patched,batch):
    # The executable template is selected only by family and predeclared flag.
    source = FORMS[family]
    if patched:
        source = source.replace('item["ref"]',"""(item['shop'], item["ref"])""")
    with TemporaryDirectory() as tmp:
        script = Path(tmp)/"program.py"
        script.write_bytes((source+DRIVER).encode())
        proc = subprocess.run([sys.executable,"-I","-B",str(script)],capture_output=True,
                              input=json.dumps(batch).encode(),timeout=10,cwd=tmp,check=True)
        return source,json.loads(proc.stdout)


def run():
    batch = list(cases())
    correct = [reference(x) for x in batch]
    for family,source in FORMS.items():
        spec = dict(fixed(),source=source,fields=dict(vendor="shop",receipt="ref",cents="minor"))
        result = preview(spec)
        assert result["status"]=="REVIEW" and not result["effects"]
        initial,before = replay(family,False,batch)
        target,after = replay(family,True,batch)
        assert source==initial and result["candidate"]==target
        assert len(before)==len(after)==192 and after==correct
        bad = sum(a!=b for a,b in zip(before,correct,strict=True))
        assert bad==96
        assert preview(dict(spec,source=target))["status"]=="HOLD"
        print("LAB_RESULT "+json.dumps(dict(method=family,tested=len(after),missed=0,
              failed_before=bad,output=digest(after)),sort_keys=True))
    from axz_p29 import run as regression
    regression()
