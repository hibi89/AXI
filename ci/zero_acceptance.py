"""Acceptance against ONLY the zipapp from the actual zero-dist archive."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]


def main():
    assert __debug__
    dist=ROOT/"zero-dist"
    zip_path=dist/"AX-ZERO.zip"
    cases=json.loads((ROOT/"packaging"/"zero"/"replay.json").read_bytes())
    with TemporaryDirectory() as tmp:
        base=Path(tmp)/"USB 검산 & AX ZERO"
        base.mkdir()
        with ZipFile(zip_path) as z:
            app=base/"AX-ZERO.pyz"
            app.write_bytes(z.read(app.name))
        sys.path.insert(0,str(app))
        from axi.zero import answer,verify_answer
        from axi import zero,zero_lab,zero_active,zero_counts,zero_engine,zero_lang,zero_induce,zero_process
        for mod in (zero,zero_lab,zero_active,zero_counts,zero_engine,zero_lang,zero_induce,zero_process):
            assert str(app) in mod.__file__
        def cli(args,question=None,code=0):
            t=perf_counter()
            p=subprocess.run([sys.executable,"-I","-B","-X","utf8",str(app),"--json",*args],
                             cwd=base,input=question,encoding="utf8",capture_output=True,timeout=30)
            assert p.returncode==code,(p.returncode,p.stderr[:800])
            return json.loads(p.stdout),round((perf_counter()-t)*1000,3)
        extra=[a for formula in cases["sources"] for a in ("--formula",formula)]
        out,cold=cli([*extra,"--vary","6,10,7","--vary","9,6,3"],cases["question"])
        assert out["lab"]["predictions"][0]["predicted"]==105 and out["value"]==6
        assert out["lab"]["shared"]["actual"]==0 and out["lab"]["shared"]["predicted"]==1
        assert [r["value"] for r in out["variations"]]==[2,3] and verify_answer(cases["question"],out)
        assert cli(["--demo","--vary","1,0,2"],code=3)[0]["status"]=="HOLD"
        assert cli([],"재고: 우유 6병, 떡 8개. 세트당 아무거나 2",3)[0]["status"]=="HOLD"
        assert cli(["--demo","--formula","a.real"])[0]["lab"]["predictions"][0]["status"]=="invalid"
        assert list(base.iterdir())==[app]

        def offline(event,args):
            if event.startswith("socket."):
                raise AssertionError("unexpected socket")
        sys.addaudithook(offline)
        rng=random.Random(9337021)
        measurements=[]
        tests=0
        # 36 newly generated capacities per family. For a two-recipe transfer,
        # independently fix the number of the first type, then finish the other.
        for kind in ("fixed","substitutes","two"):
            for _ in range(36):
                a,b,c,d=[rng.randint(1,5) for _ in range(4)]
                if kind=="fixed":
                    per=f"핀 {a}개 + 판 {b}개"
                    expected=lambda x,y:min(x//a,y//b)
                elif kind=="substitutes":
                    c=min(c,12-a-b)
                    per=f"핀 {a}개 + 판 {b}개 + 핀/판 {c}개"
                    expected=lambda x,y:max(k for k in range(1+min(x//a,y//b)) if k*(a+b+c)<=x+y)
                else:
                    per=f"핀 {a}개 + 판 {b}개 | 핀 {c}개 + 판 {d}개"
                    expected=lambda x,y:max(k+min((x-k*a)//c,(y-k*b)//d)
                                            for k in range(1+min(x//a,y//b)))
                q="재고: 핀 8개, 판 7개. 세트당 "+per
                batch=[(rng.randrange(151),rng.randrange(151)) for _ in range(32)]
                t=perf_counter()
                result=answer(q,vary=batch)
                measurements.append((perf_counter()-t)*1000)
                assert result["lab"]["active"] and verify_answer(q,result)
                for v,(x,y) in zip(result["variations"],batch,strict=True):
                    assert v["method"]=="reconstructed" and v["value"]==expected(x,y)
                    tests+=1
        assert tests==3456 and list(base.iterdir())==[app]
        measurements.sort()
        print("R001 "+json.dumps(dict(case="accept",os=sys.platform,zip=hashlib.sha256(zip_path.read_bytes()).hexdigest(),
            import_origin="AX-ZERO.pyz",model_replay=cases["job"],initial_ms=cold,models_called=0,
            no_socket=True,verified=tests,batches=len(measurements),batch_size=32,files_created=0,
            median_batch_ms=round(measurements[53],3),p95_batch_ms=round(measurements[102],3))))


if __name__=="__main__":
    main()
