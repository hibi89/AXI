"""Five-domain synthetic settlement review. No remote fetches or operator writes."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import chdir
import json
import sys
from axi import storage,domains
from axi.__main__ import automatic
from axi.task import digest,parse
from axz_p36 import task
import axi_review

ROOT = Path(__file__).resolve().parents[1]


def perform(spec):
    rid = storage.submit(spec)
    return rid,automatic(rid)["events"]


def consume(runner,rid,events):
    if hasattr(runner,"consume"):
        return runner.consume(rid,events)
    return parse(Path(".axi/workspaces",rid,"out/result.json").read_bytes())


def execute(family,version,case,trace,runner=perform):
    spec = task(case)
    name = family+"."+version
    spec.update(family=family,objective=name,evaluator_version=name)
    spec["requirements"][0].update(text=name,acceptance_ref=name)
    rid,events = runner(spec)
    assert events[-1]["state"] in ("COMPLETED","HOLD"),events[-1]["state"]
    meta = events[-2]["detail"]
    assert meta["route"]=="L1" and meta["model_calls"]==0
    parsed = consume(runner,rid,events)
    trace.append(dict(family=family,value=digest(parsed),state=events[-1]["state"]))
    return parsed


def evidence():
    scope = dict(subject="identity",target_version="B1",environment="synthetic")
    source = dict(scope,url="https://example.org/fixture/a",source_version="1",
                  published="2026-11-01",checked="2026-12-01",expires="2027-01-01",
                  value="vendor_receipt")
    return dict(scope,current="receipt",as_of="2026-12-30",sources=[source])


def flow(reason,trace,runner=perform,amount=100):
    data = evidence()
    sample = parse((ROOT/"ci/axi_review_data.json").read_bytes())
    for row in sample["rows"]:
        row["금액"] = amount
    source = data["sources"][0]
    if reason=="stale":
        source["expires"]="2026-12-20"
    if reason=="conflict":
        data["sources"].append(dict(source,url="https://example.org/fixture/b",value="receipt"))
    if reason=="version":
        source["target_version"]="B2"
    if reason=="unchanged":
        source["value"]="receipt"
    result = execute("research.evidence","v2",data,trace,runner)
    assert result["online_verified"] is False
    if result["status"]=="HOLD":
        return result["reasons"][0]
    if result["recommendation"]=="KEEP":
        return "KEEP"
    if reason=="mapping":
        sample["contract"]["roles"]["vendor"]="buyer"
    if reason=="money":
        sample["rows"].append(dict(sample["rows"][0],금액=300))
    proposal = axi_review.request_view(sample)
    if proposal["status"]!="REVIEW" or result["value"]!=proposal["identity"]:
        return "UNVERIFIED"
    code = proposal["candidate"]
    if reason=="quality":
        code += "\ndef extra(values=[]):\n    return values\n"
    quality = execute("qa.python","v3",dict(source=code),trace,runner)
    assert not quality["executed"]
    if quality["findings"]:
        return "QA"
    if digest(code)!=digest(proposal["candidate"]):
        return "CHANGED"
    rows = [dict(vendor=r["업체"],receipt=r["증빙"],cents=r["금액"]) for r in sample["rows"]]
    t = parse((ROOT/"fixtures/settlement.json").read_bytes())
    t["case"].update(identity=proposal["identity"],rows=rows)
    rid,events = runner(t)
    assert events[-2]["detail"]["model_calls"]==0
    value = consume(runner,rid,events)
    assert value==proposal["sample"]["after"]
    trace.append(dict(family=t["family"],value=digest(value),state=events[-1]["state"]))
    if value["status"]=="HOLD":
        assert value["total_cents"] is None and value["count"] is None
        return "MONEY"
    uid = digest([proposal["evidence"],trace])
    items = [dict(id="a",order=uid,state="open")]
    decision = dict(id="b",order=uid,state="cancelled" if reason=="cancel" else "approved")
    items.extend([decision,decision])
    state = execute("workflow.events","v1",dict(events=items),trace,runner)
    assert state["duplicates"]==1 and state["applied"]==2
    if state["states"][uid]!="approved":
        return "CANCELLED"
    page = execute("frontend.table","v1",dict(heading="합성 검토 <B>",columns=["건수","합계"],
                   rows=[{"건수":value["count"],"합계":value["total_cents"]}]),trace,runner)
    assert "&lt;B&gt;" in page["html"] and f"<td>{2*amount}</td>" in page["html"]
    return "REPORT"


def run():
    def guard(event,args):
        if event.startswith(("socket.","subprocess.")) or event=="os.system":
            raise RuntimeError(event)
    sys.addaudithook(guard)
    expected = dict(clean=("REPORT",5),stale=("expired_source",1),
          conflict=("conflicting_values",1),version=("no_applicable_source",1),unchanged=("KEEP",1),
          mapping=("UNVERIFIED",1),quality=("QA",2),money=("MONEY",3),cancel=("CANCELLED",4))
    results = {}
    with TemporaryDirectory() as tmp,chdir(tmp):
        for case,pair in expected.items():
            trace = []
            value = flow(case,trace)
            assert (value,len(trace))==pair,(case,value,len(trace))
            results[case]=dict(outcome=value,steps=trace)
    print("LAB_RESULT "+json.dumps(dict(method="five_domains",tested=len(results),
              missed=0,cases=results),sort_keys=True))
