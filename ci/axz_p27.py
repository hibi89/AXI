"""JSON in/out offline experiment. No file paths, subprocesses, or model calls."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import digest,parse
from axz_p26 import strict,held
from axz_p22 import ask,answer,OPTIONS
from axz_p20 import CANON
from axz_p14 import decide
from axz_p15 import fixed
from axz_p13 import TARGET


def preview(spec,choice=None):
    stop = dict(status="HOLD",effects=[])
    if type(spec) is not dict or set(spec)!={"project","revision","request","source","fields"}:
        return stop
    if type(spec["request"]) is not str or not spec["request"] or len(spec["request"])>512:
        return stop
    project = spec["project"]
    if (type(project) is not str or len(project)>128 or not project.strip()
            or not project.isprintable()):
        return stop
    fields = spec["fields"]
    if type(fields) is not dict or any(type(f) is not str or not f.strip() for f in fields.values()):
        return stop
    # Validate the source and schema before asking a policy question.
    check = decide(dict(spec,request=CANON["receipt"]))
    if check["status"]!="NO_CHANGE":
        return stop
    intent = strict(spec["request"])
    if intent=="CHOOSE":
        if choice is None:
            return dict(status="CHOOSE",**ask(spec))
        if type(choice) is not dict or set(choice)!={"reference","option"}:
            return stop
        intent = answer(spec,choice["reference"],choice["option"])
    elif choice is not None:
        return stop
    if intent not in OPTIONS:
        return stop
    candidate = decide(dict(spec,request=CANON[intent]))
    if candidate["status"] not in ("REVIEW","NO_CHANGE"):
        return stop
    result = dict(status=candidate["status"],identity=intent,effects=[],request=spec["request"])
    if candidate["status"]=="REVIEW":
        result.update(patch=candidate["patch"],candidate=candidate["candidate"])
    result["evidence"] = digest([spec,choice,result])
    return result


def cli():
    raw = sys.stdin.buffer.read(65537)
    fail = dict(status="HOLD",effects=[])
    try:
        data = parse(raw) if len(raw)<=65536 else None
        if type(data) is not dict or not {"spec"}<=set(data)<={"spec","choice"}:
            result = fail
        else:
            result = preview(data["spec"],data.get("choice"))
    except (ValueError,UnicodeError,RecursionError):
        result = fail
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"] in ("REVIEW","NO_CHANGE") else 3


def run():
    import subprocess
    from tempfile import TemporaryDirectory
    from collections import Counter
    counts = Counter()
    for text,label in held():
        result = preview(dict(fixed(),request=text))
        assert not result["effects"]
        if result["status"]=="REVIEW":
            assert label=="vendor_receipt" and result["candidate"]==TARGET
        elif result["status"]=="NO_CHANGE":
            assert label=="receipt"
        else:
            assert result["status"]=="HOLD"
        counts[result["status"]] += 1
    assert counts=={"HOLD":192,"REVIEW":12,"NO_CHANGE":12}
    with TemporaryDirectory() as tmp:
        def invoke(data,expected):
            raw = data if type(data) is bytes else json.dumps(data,ensure_ascii=False).encode()
            child = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve())],
                                   input=raw,capture_output=True,cwd=tmp,timeout=10)
            assert child.returncode==(3 if expected in ("HOLD","CHOOSE") else 0),child.stderr
            view = json.loads(child.stdout)
            assert view["status"]==expected and not view["effects"]
            return view
        payload = dict(spec=dict(fixed(),request="중복을 빼 줘"))
        question = invoke(payload,"CHOOSE")
        choice = dict(reference=question["reference"],option=1)
        assert invoke(dict(payload,choice=choice),"REVIEW")["candidate"]==TARGET
        invoke(dict(payload,choice=dict(choice,option=0)),"NO_CHANGE")
        invoke(dict(payload,choice=dict(choice,option=True)),"HOLD")
        invoke(dict(payload,choice=choice,spec=dict(payload["spec"],revision=2)),"HOLD")
        invoke(dict(spec=fixed(),path="not_allowed"),"HOLD")
        for raw in (b"?",b"0"*65537,b'{"spec":null,"spec":null}'):
            invoke(raw,"HOLD")
        assert not list(Path(tmp).iterdir())
    print("LAB_RESULT "+json.dumps(dict(method="offline_preview",tested=216,missed=0,cli=9,
          counts=counts),sort_keys=True))


if __name__=="__main__":
    raise SystemExit(cli())
