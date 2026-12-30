"""Replay a completed pure stage only within one temporary session."""
from pathlib import Path
from contextlib import chdir
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import hashlib
import json
from axi import storage
from axi.task import digest,validate
from axz_p43 import perform,flow

CASES = ("clean","stale","conflict","version","unchanged","mapping","quality","money","cancel",
         "clean","money","clean")
EXPECTED = ("REPORT","expired_source","conflicting_values","no_applicable_source","KEEP",
            "UNVERIFIED","QA","MONEY","CANCELLED","REPORT","MONEY","REPORT")
PURE = {"qa.python","backend.settlement","frontend.table"}


class Session:
    def __init__(self,selective):
        self.selective = selective
        self.cache = {}
        self.calls = []
        self.hits = []

    def __call__(self,spec):
        validate(spec)
        stage = spec["family"]
        # Never reuse scope checks or approvals. Scope ends with this session.
        eligible = self.selective and stage in PURE and spec["approved_capabilities"]==["scratch-write"]
        key = digest(["P50",spec])
        if eligible and key in self.cache:
            rid,expected = self.cache[key]
            with storage.ledger() as db:
                actual,checksum = storage.checked_spec(db,rid)
                if digest(actual)!=digest(spec) or digest(spec)!=checksum:
                    raise ValueError("changed spec")
            events = storage.report(rid)["events"]
            if events[-1]["state"]!="COMPLETED" or digest(events)!=expected:
                raise ValueError("changed receipt")
            sha = events[-1]["detail"]["artifact"]
            for path in (Path(".axi/workspaces",rid,"out/result.json"),Path(".axi/objects",sha)):
                if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
                    raise ValueError("changed content")
            self.hits.append(stage)
            return rid,events
        self.calls.append(stage)
        rid,events = perform(spec)
        if eligible and events[-1]["state"]=="COMPLETED":
            self.cache[key]=(rid,digest(events))
        return rid,events


def measure(selective,cases=CASES):
    with TemporaryDirectory() as tmp,chdir(tmp):
        session = Session(selective)
        results = []
        start = perf_counter_ns()
        for case in cases:
            trace = []
            decision = flow(case,trace,session)
            results.append((decision,trace))
        elapsed = (perf_counter_ns()-start)//1000
        assert tuple(y[0] for y in results)==EXPECTED
        assert session.calls.count("research.evidence")==len(cases)
        assert session.calls.count("workflow.events")==cases.count("clean")+cases.count("cancel")
        assert not set(session.hits)-PURE
        return dict(trace=digest(results),calls=len(session.calls),hits=len(session.hits),
                    elapsed_us=elapsed)


def run():
    rows = [measure(flag) for flag in (False,True)]
    assert rows[0]["trace"]==rows[1]["trace"] and rows[1]["calls"]<rows[0]["calls"]
    with TemporaryDirectory() as tmp,chdir(tmp):
        select = Session(True)
        assert flow("clean",[],select)=="REPORT"
        rid,_ = next(iter(select.cache.values()))
        output = Path(".axi/workspaces",rid,"out/result.json")
        output.write_bytes(b"manual change")
        try:
            flow("clean",[],select)
        except ValueError as e:
            assert str(e)=="changed content" and output.read_bytes()==b"manual change"
        else:
            raise AssertionError("changed output reused")
        assert select.calls.count("workflow.events")==1
    print("LAB_RESULT "+json.dumps(dict(method="session",tested=len(CASES),missed=0,
          rows=rows,changed="refused"),sort_keys=True))
