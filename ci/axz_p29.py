"""Regression, length boundaries and non-ASCII labels."""
import json
from axz_p28 import exercise
from axz_p27 import cli, preview, fixed, run as regression


def run():
    result = exercise(cli)
    assert not result["missed"]
    cases = ["한","예제 프로젝트","a"*128,"가"*128,"나"*129,"a"*129,
             "한\t글","\u200b","  ","\u3000","한\n글"]
    for i,label in enumerate(cases):
        view = preview(dict(fixed(),project=label))
        assert view["status"]==("REVIEW" if i<4 else "HOLD")
    for i,label in enumerate(("업체","판매 업체","가"*64,"가"*65,"\u3000","  ")):
        view = preview(dict(fixed(),fields=dict(fixed()["fields"],vendor=label)))
        assert view["status"]==("REVIEW" if i<3 else "HOLD")
    print("LAB_RESULT "+json.dumps(dict(method="label_check",extra=len(cases)+6,**result),sort_keys=True))
    regression()
