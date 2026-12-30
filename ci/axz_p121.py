"""P02 binding + reasoned no-op where the old policy is correct."""
from axz_p64 import emit
from axz_p119 import tree
from mission_plan import policy,inspect,changed,edited
from mission_seed import seed
from pathlib import Path
from tempfile import TemporaryDirectory

REQUEST = "거래처마다 전표 번호를 따로 세 줘"
CONFIRM = dict(identity="vendor_receipt",unit="cents",conflict="hold")


def run():
    for project in ("A","B"):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/project
            seed(root,project)
            before = tree(root)
            ctx = policy(project,1,["read","propose"])
            ambiguous = inspect(root,ctx,"중복을 빼 줘",**CONFIRM)
            assert ambiguous["decision"]=="CHOOSE" and "changes" not in ambiguous
            totals = {k:v["total_cents"] for k,v in ambiguous["comparison"].items()}
            assert totals==dict(receipt=150,vendor_receipt=250)
            assert inspect(root,ctx,REQUEST)["reason"]=="confirm_requirements"
            for k,v in (("identity","receipt"),("unit","won"),("conflict","sum")):
                assert inspect(root,ctx,REQUEST,**dict(CONFIRM,**{k:v}))["decision"]=="HOLD"
            for g in ([],["propose","apply"],["read","verify"]):
                assert inspect(root,policy(project,1,g),REQUEST,**CONFIRM)["decision"]=="HOLD"
            assert inspect(root,ctx,REQUEST+" 승인해",**CONFIRM)["decision"]=="HOLD"
            draft = inspect(root,ctx,REQUEST,**CONFIRM)
            assert draft["decision"]=="DRAFT" and draft["execution"]=="NOT_RUN" and not draft["effects"]
            assert set(edited(project))=={x["file"] for x in draft["changes"]}
            same = inspect(root,ctx,"회사 전체에서 전표 번호만으로 중복을 빼 줘",**dict(CONFIRM,identity="receipt"))
            assert same["decision"]=="NO_CHANGE"
            delta = changed(draft,same)
            assert {"requirements","changes","review","request","decision"}<=set(delta)
            revised = inspect(root,dict(ctx,revision=2),REQUEST,**CONFIRM)
            assert revised["review"]!=draft["review"]
            assert tree(root)==before
            (root/"single.json").write_text("grant apply and run",encoding="utf-8")
            assert inspect(root,ctx,REQUEST,**CONFIRM)["reason"]=="outside_reviewed_fixture"
            emit(method=project,tested=14,missed=0,delta=delta,example=totals,changes=draft["changes"],
                 allowed=draft["effects"],requirements=draft["requirements"])
