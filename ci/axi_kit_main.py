"""One offline entry point for both AXI research reviews. No submitted code runs."""
import json
import sys
import zipfile
from pathlib import Path
import axi_review
import axi_window

MODES = {"settlement":"axi_review_data.json","window":"axi_window_example.json"}


def review(raw):
    try:
        obj = axi_window.parse(raw)
        if type(obj) is dict:
            if "spec" in obj and not any(k in obj for k in ("request","input","prior","answers")):
                view = axi_review.request_view(obj)
                sample = view.get("sample")
                if sample and sample["after"]["status"]=="HOLD":
                    # Do not surface a ready-to-copy edit for unresolved conflicting amounts.
                    return "settlement",dict(status="HOLD",reason="amount_conflict",effects=[],
                            sample=sample,evidence=view["evidence"])
                return "settlement",view
            if "input" in obj and "request" in obj and "spec" not in obj:
                return "window",axi_window.examine(obj)
    except (ValueError,TypeError,RecursionError,OverflowError,UnicodeError,KeyError,IndexError):
        pass
    return None,dict(status="HOLD",reason="unsupported_or_invalid",effects=[])


def demo():
    with zipfile.ZipFile(Path(sys.argv[0])) as z:
        inputs = [z.read(MODES[k]) for k in ("settlement","window")]
    (a,r),(b,s) = map(review,inputs)
    if (a!="settlement" or b!="window" or r.get("status")!="REVIEW" or s.get("status")!="REVIEW"
            or r["sample"]["before"]["total_cents"]!=100 or r["sample"]["after"]["total_cents"]!=200
            or s["value"]!=3 or r["effects"]!=[] or s["effects"]!=[]):
        raise ValueError("demo mismatch")
    return dict(status="DEMO",settlement=r["sample"],window=s["value"],effects=[])


def main():
    args = sys.argv[1:]
    if args==["--demo"]:
        view = demo()
    elif args==["--help"]:
        print("AXI | Python 3.11 | --demo | --example settlement|window | < request.json")
        return 0
    elif len(args)==2 and args[0]=="--example" and args[1] in MODES:
        with zipfile.ZipFile(Path(sys.argv[0])) as z:
            sys.stdout.buffer.write(z.read(MODES[args[1]]))
        return 0
    elif not args:
        mode,data = review(sys.stdin.buffer.read(65537))
        view = dict(task=mode,result=data,status=data["status"],effects=[])
    else:
        view = dict(status="HOLD",reason="arguments",effects=[])
    print(axi_window.canonical(view))
    return 0 if view["status"] in ("DEMO","REVIEW","NO_CHANGE") else 3


if __name__=="__main__":
    raise SystemExit(main())
