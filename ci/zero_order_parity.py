"""Metamorphic development tests on fresh names, permutations and contradictory variants."""
import sys
from random import Random
from pathlib import Path
from math import factorial
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from zero_work_parity import compare,web_engine
from zero_order_cases import PROBLEMS,RISK
from axi.zero_work import answer,verify


def variants():
    for q,result in PROBLEMS:
        for offer in (None,{},{"order":result},{"order":result[::-1]}):
            assert answer(q,draft=offer).get("value")==result
            yield q,None,offer
    for q in RISK:
        assert answer(q)["status"]=="HOLD"
        yield q,None,None
    rng=Random(120630)
    for i in range(80):
        n=3+i%4
        steps=[v+str(i) for v in rng.sample(["기록","편집","배합","세척","주입","누름","펼침","대조","스캔","착색"],n)]
        names=steps[:]
        rng.shuffle(names)
        start="작업은 "+", ".join(names)+". "
        parts=[rng.choice([f"{u}는 {v}보다 먼저야",f"{v}는 {u} 뒤에 와",f"{v} 전에 {u}를 해",
                           f"{v}가 {u} 바로 뒤에 와",f"{u} 직후에 {v}를 해"])
               for u,v in zip(steps,steps[1:])]
        # The disconnected first item is free at either end even with immediate successors.
        for mode,lines in [("one",parts),("multiple",parts[1:]),
                            ("impossible",parts+[steps[-1]+"는 "+steps[0]+"보다 먼저야"])]:
            lines=lines[:]
            rng.shuffle(lines)
            q=start+". ".join(lines)+". 순서를 알려줘."
            offer={"order":steps[::-1]}
            got=answer(q,draft=offer)
            assert got.get("audit",{}).get("checks")==factorial(n),(q,got)
            assert (got.get("value")==steps if mode=="one" else got.get("reason")==mode),(q,mode,got)
            assert verify(q,None,got,draft=offer)
            yield q,None,offer
    # A multiline inventory, an empty proposal and a problem at the eight-name cap.
    for sep in ["\n","\r\n"]:
        yield sep.join(["항목은 토리, 종이, 상자","종이는 토리보다 먼저야","토리는 상자보다 먼저야","순서는?"]),None,{"order":[]}
    q="작업은 A, B, C, D, E, F, G, H. "+"".join(f"{a}는 {b}보다 먼저야. " for a,b in zip("ABCDEFG","BCDEFGH"))+"순서는?"
    assert answer(q)["value"]==list("ABCDEFGH")
    yield q,None,{"order":list("HGFEDCBA")}


if __name__=="__main__":
    assert __debug__
    compare(variants(),web_engine())
