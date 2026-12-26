"""Exact findings on the frozen synthetic suite. Never run the submitted snippets."""
from contextlib import chdir
from pathlib import Path
import hashlib
import json
import os
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT/"packaging"/"AXI-1106d49.zip"
CASES=ROOT/"benchmarks/flow40/cases.json"


def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


def main():
    assert sys.flags.optimize==0 and hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=="7be7623712c53e1e86ccec5029f1cc9ffbdb556f3924a67f9b3dd38dbab64e14"
    corpus=CASES.read_text(encoding="utf8").encode()
    cases=json.loads(corpus)
    assert [x["id"] for x in cases]==list(range(1,41))
    print("FLOW_SET",hashlib.sha256(corpus).hexdigest())
    with tempfile.TemporaryDirectory() as tmp,chdir(tmp):
        with zipfile.ZipFile(ARCHIVE) as z:
            z.extract("axi.pyz")
        target=Path("axi.pyz").resolve()
        sys.path.insert(0,str(target))
        from axi import domains,transfer,model
        from axi.__main__ import automatic
        assert str(domains.__file__).startswith(str(target))
        model.Ollama.generate=lambda *a,**kw:os._exit(97)
        sys.addaudithook(offline)
        source=Path("sample.py")
        for case in cases:
            source.write_text(case["source"],encoding="utf8")
            row={"case":case["id"],"want":case["want"]}
            for version in (2,3):
                rid=domains.submit_review(source,flow=version==3)
                events=automatic(rid)["events"]
                assert events[-1]["state"]=="COMPLETED"
                assert events[-2]["detail"]["model_calls"]==0
                data=json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())
                assert data["executed"] is False and len(data["rules"])==(7 if version==3 else 5)
                found=[[x["line"],x["rule"]] for x in data["findings"]]
                assert transfer.export_table(rid)["rows"]==len(found)
                row["v"+str(version)]=found
            print("FLOW_CASE",json.dumps(row),flush=True)
            assert row["v3"]==case["want"]


if __name__=="__main__":
    main()
