"""Freeze contract inputs, candidate budgets, distinct evidence and initial failures."""
from axi.expression import Program
from axi.task import digest
from axi.backend40 import score
from axz_p64 import emit
from discovery_corpus import dataset
import inspect
import discovery_corpus


def run():
    groups = set()
    for group in ("properties","transfer"):
        pairs,judge = dataset(group)
        assert len(pairs)==len(judge)==12
        assert groups.isdisjoint(judge)
        groups.update(judge)
        for key,packet in pairs:
            rows = judge[key]
            assert len(rows)==60 and len(packet["examples"])==4
            assert len({digest(x) for x,y in rows+packet["examples"]})==64
            assert score(Program(packet["source"]),rows)[1]
            assert score(Program(packet["source"]),packet["examples"])[1]
        emit(method=group,tested=len(pairs),missed=0,requests=digest(pairs),
             held=digest(judge),failed_before=12,probes=720,
             code=digest(inspect.getsource(discovery_corpus).replace("\r\n","\n")))
