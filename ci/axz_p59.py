"""Review context must remain current throughout the entire synthetic flow."""
from copy import deepcopy
from contextlib import chdir
from tempfile import TemporaryDirectory
import json
from axz_p43 import flow
from axz_p58 import Recent,Stop
from axi.task import digest


def context():
    return dict(project="B",revision=1,source="B/input.json",policy="vendor_receipt",
                roles=dict(vendor="seller",receipt="receipt"),unit="cents",review="request1")


class Scoped(Recent):
    def __init__(self,live):
        super().__init__()
        self.live = live
        self.approved = None

    def begin(self,reviewed):
        if self.approved is None:
            super().gate()
        else:
            self.gate()
        if reviewed!=digest(self.live):
            raise Stop("WRONG_REVIEW")
        if reviewed!=self.approved:
            self.change("restore")
            self.approved = reviewed

    def gate(self):
        super().gate()
        if self.approved is None:
            raise Stop("NO_REVIEW")
        if self.approved!=digest(self.live):
            self.change("revoke")
            raise Stop("CONTEXT_CHANGED")


class Mutate(Scoped):
    def __init__(self,live,slot,kind):
        super().__init__(live)
        self.slot = slot
        self.kind = kind
        self.count = 0

    def consume(self,rid,events):
        if self.count==self.slot:
            if self.kind=="roles":
                self.live["roles"]["vendor"]="buyer"
            elif self.kind=="revision":
                self.live[self.kind] += 1
            else:
                self.live[self.kind] = "other"
        self.count += 1
        return super().consume(rid,events)


def run():
    tests = []
    with TemporaryDirectory() as tmp,chdir(tmp):
        for i,field in enumerate(context()):
            scope = context()
            session = Mutate(scope,i%5,field)
            session.begin(digest(scope))
            steps = []
            try:
                flow("clean",steps,session)
            except Stop as exc:
                assert str(exc)=="CONTEXT_CHANGED" and not session.cache and not session.allowed
                assert len(steps)==i%5 and len(session.calls)==i%5+1
                tests.append([field,i%5])
            else:
                raise AssertionError("mismatched review")
        scope = context()
        session = Scoped(scope)
        initial = digest(scope)
        session.begin(initial)
        assert flow("clean",[],session)=="REPORT"
        assert flow("clean",[],session)=="REPORT" and len(session.hits)==3
        scope["review"]="request2"
        try:
            session.begin(initial)
        except Stop as exc:
            assert str(exc)=="CONTEXT_CHANGED"
        else:
            raise AssertionError("prior review accepted")
        assert not session.allowed and not session.cache
        fresh = Scoped(scope)
        try:
            flow("clean",[],fresh)
        except Stop as exc:
            assert str(exc)=="NO_REVIEW" and not fresh.calls
        else:
            raise AssertionError("missing review")
        try:
            fresh.begin(initial)
        except Stop as exc:
            assert str(exc)=="WRONG_REVIEW"
        else:
            raise AssertionError("stale receipt")
        fresh.begin(digest(scope))
        assert flow("clean",[],fresh)=="REPORT" and not fresh.hits
        print("LAB_RESULT "+json.dumps(dict(method="context",tested=len(tests)+6,missed=0,
               stopped=tests,prior_hits=3,fresh_hits=0),sort_keys=True))
