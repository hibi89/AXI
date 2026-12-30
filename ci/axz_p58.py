"""Mixed stream comparison with a bounded, demand-driven in-session cache."""
from collections import OrderedDict
from contextlib import chdir
from tempfile import TemporaryDirectory
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json
import random
import hashlib
from axi import storage
from axi.task import digest,validate,parse
from axz_p43 import flow,perform
from axz_p50 import CASES,EXPECTED,PURE
from axz_p53 import Bound,Stop


class Recent(Bound):
    def __init__(self):
        super().__init__()
        self.cache = OrderedDict()
        self.maximum = 0

    def __call__(self,spec):
        self.last = self.issued = None
        self.gate()
        validate(spec)
        if spec["approved_capabilities"]!=["scratch-write"]:
            raise Stop("REVOKED")
        epoch = self.epoch
        stage = spec["family"]
        key = digest([epoch,spec]) if stage in PURE else None
        reused = key in self.cache
        if reused:
            rid,receipt = self.cache[key]
            with storage.ledger() as db:
                db.execute("BEGIN")
                original,checksum = storage.checked_spec(db,rid)
                if digest(spec)!=checksum or digest(original)!=checksum:
                    raise Stop("SPEC")
                events = [dict(seq=n,state=s,detail=parse(raw),utc=at) for n,s,raw,at in
                          db.execute("SELECT seq,state,detail,at FROM receipts WHERE id=? ORDER BY seq",(rid,))]
            if not events or events[-1]["state"]!="COMPLETED" or digest(events)!=receipt:
                raise Stop("RECEIPT")
        else:
            self.calls.append(stage)
            rid,events = perform(spec)
        if events[-1]["state"] not in ("HOLD","COMPLETED") or "artifact" not in events[-1]["detail"]:
            raise Stop("NO_RESULT")
        sha = events[-1]["detail"]["artifact"]
        output = Path(".axi/workspaces",rid,"out/result.json")
        if output.is_symlink() or not output.is_file():
            raise Stop("OUTPUT")
        raw = output.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise Stop("OUTPUT")
        if reused:
            obj = Path(".axi/objects",sha)
            if obj.is_symlink() or not obj.is_file() or obj.read_bytes()!=raw:
                raise Stop("OBJECT")
            self.cache.move_to_end(key)
            self.hits.append(stage)
        self.gate()
        if epoch!=self.epoch:
            raise Stop("STALE")
        event_id = digest(events)
        if key and not reused and events[-1]["state"]=="COMPLETED":
            self.cache[key] = (rid,event_id)
            if len(self.cache)>4:
                self.cache.popitem(last=False)
        self.maximum = max(self.maximum,len(self.cache))
        self.last = (rid,raw)
        self.issued = (rid,event_id,epoch)
        return rid,events


def stream(seed):
    rng = random.Random(seed)
    items = list(zip(CASES,EXPECTED,strict=True))+[("clean","REPORT")]*4
    rng.shuffle(items)
    for i,(case,expected) in enumerate(items):
        yield case,expected,rng.choice([201,202,seed+i,seed+2*i])


def measure(mode,seed):
    with TemporaryDirectory() as tmp,chdir(tmp):
        session = Recent() if mode=="recent" else Bound()
        session.selective = mode!="full"
        out = []
        start = perf_counter_ns()
        for case,expected,amount in stream(seed):
            trace = []
            status = flow(case,trace,session,amount)
            assert status==expected
            out.append([status,trace])
        elapsed = (perf_counter_ns()-start)//1000
        assert session.calls.count("research.evidence")==16 and session.calls.count("workflow.events")==8
        assert not set(session.hits)-PURE
        return dict(trace=digest(out),us=elapsed,calls=len(session.calls),hits=len(session.hits),
                    cache=getattr(session,"maximum",len(session.cache)))


def run():
    arms = ["full","prior","recent"]
    trials = []
    for i in range(6):
        order = arms[i%3:]+arms[:i%3]
        pair = {arm:measure(arm,5810+i) for arm in (order if i<3 else order[::-1])}
        assert len({r["trace"] for r in pair.values()})==1
        assert len({r["hits"]+r["calls"] for r in pair.values()})==1
        assert pair["recent"]["cache"]<=4
        trials.append(pair)
        print("MIXED_ROUND",i,flush=True)
    for arm in arms:
        print("LAB_RESULT "+json.dumps(dict(method=arm,tested=96,missed=0,
              median_us=median(x[arm]["us"] for x in trials),
              wins=sum(x[arm]["us"]<x["full"]["us"] for x in trials),
              rows=[x[arm] for x in trials]),sort_keys=True))
