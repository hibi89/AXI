"""Late validation must continue after filling the five visible excerpts."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_generation_slot import ROOT,unpack

DRIVER = r'''
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi.model import offline_ask
assert str(sys.modules["axi.model"].__file__).startswith(sys.argv[1])
p=Path("f.csv")
q="key=X -> name"
for sep in ("\r","\n","\r\n"):
    head="key,name"
    data=sep.join([head]+[f"X,{n}" for n in range(7)]+["X,5"]*2000)+sep
    p.write_bytes(data.encode())
    r=offline_ask(q,[p])
    assert r["more_values"] and r["matches"]==2007
    assert [x["line"] for x in r["excerpts"]]==list(range(2,7))
    assert all(x["header"]==head for x in r["excerpts"])
    for bad,why in (("X,","invalid_record"),("Z,x,x","table_format"),('X,"','table_format')):
        p.write_bytes((data+bad).encode())
        assert offline_ask(q,[p])["reason"]==why
    p.write_bytes((head+sep+'X,"ab,cd"').encode())
    r=offline_ask(q,[p])
    assert r["answer"]=="ab,cd" and r["excerpts"][0]["text"]=='X,"ab,cd"'
print("MEM_OK")
'''


def exercise(case,archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        target=unpack(case,root,*archive) if archive else ROOT/"src"
        result=subprocess.run([sys.executable,"-I","-B","-c",DRIVER,str(target)],
                              cwd=root,timeout=25,capture_output=True)
        case.assertEqual(result.returncode,0,result.stderr[-900:])
        print(result.stdout.decode().strip())


class TableMemory(unittest.TestCase):
    def test_mem_source(self):
        exercise(self)

    def test_mem_package(self):
        exercise(self,("AXI-ebd2a12.zip","82efdd734348220091c6c27d321aa46a657011004448afcc577ab0c6d2bee643"))
