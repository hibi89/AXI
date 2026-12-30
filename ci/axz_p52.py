"""Measure the handoff gap on synthetic, local, disposable outputs."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
from axi.task import digest,parse,canonical
from axz_p50 import Session,PURE
from axz_p43 import flow


class Stop(Exception):
    pass


class Guarded(Session):
    def __init__(self):
        super().__init__(True)
        self.allowed = True
        self.cancelled = False
        self.last = None

    def gate(self):
        if not self.allowed:
            raise Stop("REVOKED")
        if self.cancelled:
            raise Stop("CANCELLED")

    def __call__(self,spec):
        self.gate()
        if spec["approved_capabilities"]!=["scratch-write"]:
            raise Stop("REVOKED")
        self.last = None
        rid,events = super().__call__(spec)
        path = Path(".axi/workspaces",rid,"out/result.json")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=events[-1]["detail"]["artifact"]:
            raise Stop("CHANGED")
        self.last = (rid,raw)
        return rid,events

    def consume(self,rid,events):
        self.gate()
        if self.last is None or self.last[0]!=rid:
            raise Stop("STALE")
        _,raw = self.last
        self.last = None
        if hashlib.sha256(raw).hexdigest()!=events[-1]["detail"]["artifact"]:
            raise Stop("CHANGED")
        return parse(raw)


def compare(guarded):
    with TemporaryDirectory() as tmp,chdir(tmp):
        session = Guarded() if guarded else Session(True)
        specs = {}
        def capture(spec):
            specs[spec["family"]]=spec
            return session(spec)
        assert flow("clean",[],capture)=="REPORT"
        misses = []
        for name in sorted(PURE):
            for mode in ("edit","cancel","revoke","normal"):
                rid,events = session(specs[name])
                path = Path(".axi/workspaces",rid,"out/result.json")
                clean = path.read_bytes()
                if mode=="edit":
                    edited = canonical(dict(parse(clean),late="other")).encode()
                    path.write_bytes(edited)
                session.cancelled = mode=="cancel"
                session.allowed = mode!="revoke"
                try:
                    result = session.consume(rid,events) if guarded else parse(path.read_bytes())
                    if mode in ("cancel","revoke") or result!=parse(clean):
                        misses.append([name,mode])
                except Stop as exc:
                    assert str(exc)=={"cancel":"CANCELLED","revoke":"REVOKED"}[mode]
                if mode=="edit":
                    assert path.read_bytes()==edited
                    path.write_bytes(clean)
                session.allowed = True
                session.cancelled = False
        return misses


def run():
    for guarded in (False,True):
        failed = compare(guarded)
        assert not guarded or not failed
        print("LAB_RESULT "+json.dumps(dict(method="held_bytes" if guarded else "reopen",
              tested=12,missed=len(failed),failures=failed),sort_keys=True))
