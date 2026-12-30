"""Paired status mapping for final amount conflict. Baseline is the source-review status."""
from copy import deepcopy
from pathlib import Path
import sys
import json
from tempfile import TemporaryDirectory
from axz_p95 import inspect,start,ROOT
from axz_p64 import emit
import axi_review
from build_axi_kit import build


def run():
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        inspect(home)
        kit = home/"다른 위치"/"악시 검토.pyz"
        source = json.loads((ROOT/"axi_review_data.json").read_bytes())
        baseline = 0
        failed = 0
        count = 0
        for a in range(3):
            for b in range(3):
                for same in (False,True):
                    for reverse in (False,True):
                        obj = deepcopy(source)
                        rows = obj["rows"]
                        rows[0]["금액"],rows[1]["금액"] = a,b
                        if same:
                            rows[1]["업체"] = rows[0]["업체"]
                        if reverse:
                            rows.reverse()
                        expect = same and a!=b
                        old = axi_review.request_view(obj)
                        baseline += expect and old["status"]!="HOLD"
                        data = json.dumps(obj).encode()
                        result = json.loads(start(home,kit,data=data,status=3 if expect else 0))
                        view = result["result"]
                        assert view["status"]==result["status"] and result["effects"]==[]
                        if expect:
                            failed += view["status"]!="HOLD"
                            assert view["reason"]=="amount_conflict" and "candidate" not in view
                            assert view["sample"]["after"]==dict(status="HOLD",count=None,total_cents=None)
                        else:
                            assert view["status"]=="REVIEW" and "candidate" in view
                            assert view["sample"]["after"]==dict(status="OK",count=1 if same else 2,
                                                                   total_cents=a if same else a+b)
                        count += 1
        emit(method="before_mapping",tested=count,missed=baseline)
        emit(method="after_mapping",tested=count,missed=failed)
        assert baseline==12 and failed==0
