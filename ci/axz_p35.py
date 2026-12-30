"""Exercise the isolated source with evidence-bearing JSON, then compare baseline."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import subprocess
import shutil
from tempfile import TemporaryDirectory
import axi_review as api
from axz_p34 import trials, fixed
from axz_p28 import exercise


def run():
    original = json.loads((Path(__file__).parent/"axi_review_data.json").read_bytes())
    for name,rows,contract,expected in trials():
        assert api.request_view(dict(spec=fixed(),rows=rows,contract=contract))["status"]==expected
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"review.py"
        shutil.copyfile(api.__file__,path)
        calls = []
        def invoke(obj,expected):
            raw = json.dumps(obj,ensure_ascii=False).encode()
            assert len(raw)<=65536
            p = subprocess.run([sys.executable,"-I","-B",str(path)],cwd=tmp,input=raw,
                     capture_output=True,timeout=15)
            assert p.returncode==(3 if expected in ("HOLD","CHOOSE") else 0),p.stderr
            result = json.loads(p.stdout)
            assert result["status"]==expected and result["effects"]==[]
            calls.append(expected)
            return result

        a = invoke(original,"REVIEW")
        assert a["sample"]["after"]["total_cents"]==200
        rows = original["rows"]
        b = invoke(dict(original,rows=rows*250),"REVIEW")
        assert b["sample"]["rows"]==500 and b["sample"]["after"]==a["sample"]["after"]
        invoke(dict(original,rows=rows*251),"HOLD")
        invoke(dict(original,contract=None),"CHOOSE")
        invoke(dict(original,rows=None),"HOLD")
        c = invoke(dict(original,rows=rows+[dict(rows[0],금액=300)]),"REVIEW")
        assert c["sample"]["after"]==dict(status="HOLD",count=None,total_cents=None)
        q = deepcopy(original)
        q["spec"]["request"] = "중복을 빼 줘"
        prompt = invoke(q,"CHOOSE")
        q["choice"] = dict(reference=prompt["reference"],option=1)
        assert invoke(q,"REVIEW")["sample"]==a["sample"]
        invoke(dict(q,rows=rows[::-1]),"HOLD")
        invoke(dict(q,contract=dict(q["contract"],unit="dollars")),"HOLD")
        q["choice"]["option"] = 0
        assert invoke(q,"NO_CHANGE")["sample"]["after"]["total_cents"]==100
        assert list(Path(tmp).iterdir())==[path]
    audit = exercise(api.cli)
    assert audit["missed"]==0
    print("LAB_RESULT "+json.dumps(dict(method="sample_cli",tested=len(calls),missed=0,
          calls=calls,regression=audit["tested"],example=a["sample"]),sort_keys=True))
