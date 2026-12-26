"""Offline synthetic relay. No environment data, runtime files or ledger contents in logs."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import zipfile


def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(98)


sys.addaudithook(offline)
from argparse import Namespace

root = Path.cwd().resolve()
sys.path.insert(0, str(root/"app/axi.pyz"))
from axi import model, node, registry, storage, transform
from axi.task import relative, parse

assert sys.flags.isolated and sys.flags.no_site
assert str(transform.__file__).startswith(str(root/"app/axi.pyz"))
model.Ollama.generate = lambda *a, **kw: os._exit(97)
task = parse(Path("app/fixtures/cart.json").read_bytes())
phase = sys.argv[1]
data = json.load(sys.stdin)
facts = dict(phase=phase, model_calls=0)
outgoing = {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pair(x,n,y):
    return [dict(prices=x,discount=n),y]


def attempt(path, prices, discount, expected):
    run = storage.submit(dict(task,case=dict(prices=prices,discount=discount)))
    try:
        node.operate(Namespace(op="run",file=path,run_id=run))
    except PermissionError:
        if expected is not None:
            raise
    events = storage.report(run)["events"]
    result = Path(".axi/workspaces",run,"out/result.json")
    if expected is None:
        assert events[-1]["state"] == "HOLD" and not result.exists()
        assert "artifact" not in events[-1]["detail"]
        facts["blocked"] = True
        return
    assert events[-1]["state"] == "COMPLETED"
    assert events[-2]["detail"]["route"] == "AXNODE" and events[-2]["detail"]["model_calls"] == 0
    assert parse(result.read_bytes()) == {"value":expected}
    assert sha(result.read_bytes()) == events[-1]["detail"]["artifact"]
    facts["answer"] = expected


def encode(folder):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                body = p.read_bytes()
                assert str(root).lower().encode() not in body.lower()
                archive.writestr(p.relative_to(folder).as_posix(),body)
    raw = buf.getvalue()
    assert len(raw) <= 23000
    return base64.b64encode(raw).decode(),sha(raw)


def receive():
    payload = base64.b64decode(data["payload"],validate=True)
    assert len(payload) <= 23000 and sha(payload) == data["fingerprint"]
    folder = Path("transfer")
    folder.mkdir()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        files = archive.infolist()
        assert len(files)<=120 and sum(x.file_size for x in files)<=1024*1024
        for entry in files:
            parts = relative(entry.filename).parts
            assert parts[0] == "data" or entry.filename == "inventory.json"
            path = folder.joinpath(*parts)
            path.parent.mkdir(exist_ok=True,parents=True)
            with path.open("xb") as target:
                target.write(archive.read(entry))
    manifest = parse((folder/"inventory.json").read_bytes())
    for name in manifest["dirs"]:
        (folder/"data").joinpath(*relative(name).parts).mkdir(parents=True,exist_ok=True)
    auth = manifest["authority"]
    proof = data["proof"]
    try:
        storage.snapshot_check(folder,proof,"0"*64,restore=True)
    except storage.RestoreHold as exc:
        assert str(exc) == "authority_mismatch"
    else:
        raise AssertionError("unexpected restore")
    assert not Path(".axi").exists()
    receipt = storage.snapshot_check(folder,proof,auth,restore=True)
    assert receipt["status"] == "BOUND" and receipt["authority"] != auth
    facts.update(rebound=True,wrong_authority="HOLD",snapshot=data["fingerprint"])


if phase == "send":
    train = [pair([50,90],10,130),pair([3,7],14,0),pair([8,11,1],4,16)]
    plan = transform.induce(task,train)
    key = transform.induce(task,train,plan["evidence"])["node"]
    ref = key,1,registry.search(key)[0]["sha256"]
    report = transform.check_lesson(*ref,transform.lesson_challenge(*ref),[0,4,0,115])
    assert report["state"] == "validated"
    registry.change(key,1,"promote","synthetic")
    path = Path(node.write_package(key)["file"])
    attempt(path,[12,16,5],6,27)
    snap = storage.snapshot_create()
    folder = Path(snap["folder"])
    assert storage.snapshot_check(folder,snap["evidence"],snap["authority"])["status"]=="VERIFIED"
    payload,fingerprint = encode(folder)
    outgoing.update(payload=payload,fingerprint=fingerprint,proof=snap["evidence"])
    facts.update(snapshot=fingerprint,bytes=len(base64.b64decode(payload)))
else:
    receive()
    path, = Path(".axi/experiences").glob("*/backend.axnode")
    assert node.preflight(path)["status"] == "MATCH"
    item, = registry.search("")
    key = item["node"]
    original, = Path(".axi/checks").glob("*.json")
    assert sha(original.read_bytes()) == original.stem
    saved = parse(original.read_bytes())
    additional = [pair([9,8],4,13),pair([1],10,0),pair([90,80],3,100)]
    if phase == "receive":
        attempt(path,[2,8],15,0)
        report = transform.revalidate(key,1,saved,additional)
        assert report["state"]=="quarantined" and report["passed"]==2
        export = transform.export_notice(key,1)
        warning = Path(export["file"]).read_bytes()
        outgoing.update(warning=base64.b64encode(warning).decode())
        facts.update(notice=sha(warning),passed=2)
    else:
        assert phase == "review"
        warning = base64.b64decode(data["warning"],validate=True)
        assert len(warning)<4096
        args = key,1,parse(warning),saved,additional
        preview = transform.apply_notice(*args)
        assert preview["status"]=="MISMATCH" and preview["failed_rows"]==[3]
        assert node.preflight(path)["status"]=="MATCH"
        result = transform.apply_notice(*args,approve=preview["evidence"])
        assert result["status"]=="QUARANTINED"
        facts.update(notice=sha(warning),before="MATCH",failed_rows=[3])
    assert node.preflight(path)["status"]=="HOLD"
    attempt(path,[2,8],15,None)
facts.update(node_file=sha(path.read_bytes()),preflight=node.preflight(path)["status"])
print(json.dumps(dict(facts=facts,outgoing=outgoing)))
