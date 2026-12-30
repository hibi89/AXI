"""Exercise a monotonic session epoch and one-use verified result across all stages."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from axi.task import digest,parse,canonical
from axz_p43 import flow
from axz_p50 import EXPECTED, CASES
from axz_p52 import Guarded,Stop


class Bound(Guarded):
    def __init__(self):
        super().__init__()
        self.epoch = 1
        self.issued = None

    def change(self,mode):
        self.epoch += 1
        self.cache.clear()
        self.last = None
        self.allowed = mode=="restore"
        self.cancelled = mode=="cancel"
        if self.cancelled:
            self.allowed = True

    def __call__(self,spec):
        self.issued = None
        epoch = self.epoch
        rid,events = super().__call__(spec)
        self.issued = (rid,digest(events),epoch)
        return rid,events

    def consume(self,rid,events):
        self.gate()
        current = self.issued
        self.issued = None
        if current!=(rid,digest(events),self.epoch):
            self.last = None
            raise Stop("STALE")
        return super().consume(rid,events)


class Inject(Bound):
    def __init__(self,target,mode):
        super().__init__()
        self.target,self.mode = target,mode
        self.seen = 0
        self.edit = None

    def consume(self,rid,events):
        index = self.seen
        self.seen += 1
        if index==self.target:
            if self.mode=="edit":
                path = Path(".axi/workspaces",rid,"out/result.json")
                raw = canonical(dict(parse(path.read_bytes()),later=True)).encode()
                path.write_bytes(raw)
                self.edit = path,raw
            else:
                self.change(self.mode)
                if self.mode=="restore":
                    self.change("revoke")
                    self.change("restore")
        result = super().consume(rid,events)
        try:
            super().consume(rid,events)
        except Stop as exc:
            assert str(exc)=="STALE"
        else:
            raise AssertionError("read twice")
        return result


def run():
    with TemporaryDirectory() as tmp,chdir(tmp):
        baseline = []
        assert flow("clean",baseline)=="REPORT"
        for stage in range(5):
            for mode in ("edit","cancel","revoke","restore"):
                session = Inject(stage,mode)
                trace = []
                try:
                    outcome = flow("clean",trace,session)
                except Stop as exc:
                    assert str(exc)==dict(cancel="CANCELLED",revoke="REVOKED",restore="STALE")[mode]
                    assert len(trace)==stage and len(session.calls)==stage+1
                else:
                    assert mode=="edit" and outcome=="REPORT" and trace==baseline
                    path,edited = session.edit
                    assert path.read_bytes()==edited
        runner = Bound()
        for case,expected in zip(CASES,EXPECTED,strict=True):
            assert flow(case,[],runner)==expected
        assert len(runner.hits)==10
        runner.change("revoke")
        runner.change("restore")
        assert flow("clean",[],runner)=="REPORT" and len(runner.hits)==10
        print("LAB_RESULT "+json.dumps(dict(method="bound_flow",tested=20,missed=0,
              regressions=len(CASES),hits=len(runner.hits),trace=digest(baseline)),sort_keys=True))
