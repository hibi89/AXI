"""A compact view cannot ignore missing history or corrupt unmatched versions."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_generation_slot import ROOT, unpack

DRIVER = r'''
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi import registry as r
from axi.task import canonical,digest
assert str(r.__file__).startswith(sys.argv[1])
def insert(node,version,state,problem=None):
    body=dict(node=node,name="backend.axnode",version=version,family="backend.settlement",
              identity="receipt",strategy="split.v1",private="not in summary")
    if problem=="inside":
        body["node"]="other"
    if problem=="version":
        body["version"]=True
    with r.registry() as db:
        db.execute("INSERT INTO versions VALUES(?,?,?,?)",(node,version,canonical(body),
                   digest(body) if problem!="hash" else "0"*64))
        if problem!="missing":
            for action in ("draft",state):
                db.execute("INSERT INTO changes(node,version,action,evidence) VALUES(?,?,?,?)",
                           (node,version,action,"{}"))
insert("b",1,"revoked")
insert("a",2,"retired")
insert("a",1,"promoted")
assert r.discover("정산 철회")["count"]==1
assert r.discover("정산 철회")["candidates"][0]["node"]=="b"
assert [x["status"] for x in r.search("")]==["promoted","retired","revoked"]
assert [x["status"] for x in r.discover("")["candidates"]]==["promoted","retired","revoked"]
assert all(x["private"] for x in r.search("정산"))
assert "private" not in str(r.discover("정산"))
insert("zz",1,"draft",sys.argv[2])
for fn in (r.search,r.discover):
    try:
        fn("정산 철회")
    except ValueError:
        pass
    else:
        raise AssertionError("corruption ignored")
print("SCALE_OK",sys.argv[2])
'''


def exercise(case,archive=None):
    for problem in ("hash","inside","version","missing"):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            target=unpack(case,folder,*archive) if archive else ROOT/"src"
            run=subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),problem],
                               cwd=folder,timeout=30,capture_output=True)
            case.assertEqual(run.returncode,0,run.stderr[-800:])
            print(run.stdout.decode().strip())


class RegistryScale(unittest.TestCase):
    def test_scale_source(self):
        exercise(self)

    def test_scale_package(self):
        exercise(self,("AXI-f0234d3.zip","31db7584cdb977d318c46920d0251031859fe33f09de08b3f48b7f1b84d41bae"))
