"""Check the committed artifact, exercise both public entry points and negative cases."""
from pathlib import Path
import hashlib
import json
from tempfile import TemporaryDirectory
from axz_p64 import emit
from axz_p95 import start,ROOT
from axz_p97 import EXPECTED
from build_axi_kit import build


def run():
    stored = ROOT.parent/"reports"/"52731637713"/"axi-review.pyz"
    raw = stored.read_bytes()
    assert raw==build() and hashlib.sha256(raw).hexdigest()==EXPECTED
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        kit = home/"검토 파일.pyz"
        kit.write_bytes(raw)
        assert b"DEMO" in start(home,kit,"--demo")
        for mode in ("window","settlement"):
            example = start(home,kit,"--example",mode)
            assert json.loads(start(home,kit,data=example))["task"]==mode
        sample = json.loads(example)
        sample["spec"]["request"]="중복을 빼 줘"
        q = json.loads(start(home,kit,data=json.dumps(sample).encode(),status=3))
        assert q["status"]=="CHOOSE"
        sample["choice"] = dict(reference=q["result"]["reference"],option=1)
        assert json.loads(start(home,kit,data=json.dumps(sample).encode()))["status"]=="REVIEW"
        sample["rows"][0]["금액"] = 91
        assert json.loads(start(home,kit,data=json.dumps(sample).encode(),status=3))["status"]=="HOLD"
        assert kit.read_bytes()==raw and list(home.iterdir())==[kit]
    emit(method="committed_kit",tested=6,missed=0,sha256=EXPECTED)
