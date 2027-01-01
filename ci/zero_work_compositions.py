"""Development sweeps for novel column names, row grouping, ties and boundary polarity."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from collections import Counter
from random import Random
from statistics import median
from axi.zero_work import answer,verify
from zero_work_parity import compare,web_engine
from speed_r008 import emit


def probes():
    rng=Random(654)
    for i in range(48):
        outcome="증분"+str(i)
        bucket="부호"+str(i)
        level="한도"+str(i)
        work="투입"+str(i)
        threshold=rng.randrange(2,18)
        n=rng.randrange(1,4)
        factor=rng.randrange(2,9)
        A,B,C="새벽"+str(i),"아침"+str(i),"한낮"+str(i)
        labels=[A,B,C]
        rows=[]
        for j in range(15):
            values=[threshold,threshold+1,threshold-1,0,10**9] if j<5 else [rng.randrange(0,24)]*5
            part=[(outcome,values[j%5]),(level,rng.choice([threshold,5,8,1])),
                  (bucket,labels[j%3]),(work,rng.choice([threshold,threshold+1,threshold-1,0,5]))]
            rng.shuffle(part)
            rows.append(dict(part))
        all_ids=list(range(1,len(rows)+1))
        wrong=dict(mode="sum",target=outcome,all=[],any=[],exclude=[])
        # Mutating both values and column order should never change the semantics.
        def item(question,value,ids,arm=wrong):
            return question,rows,arm,value,ids
        def vals(key):
            return [r[outcome] for r in rows if r[bucket]==key]
        yield item(f"{bucket}별로 {outcome}의 합계", {k:sum(vals(k)) for k in labels},all_ids)
        yield item(f"{bucket}마다 {outcome} 중앙값", {k:median(vals(k)) for k in labels},all_ids)
        for key,sign in (("높은",-1),("작은",1)):
            taken=set()
            for label in labels:
                ranked=sorted((sign*r[outcome],j) for j,r in enumerate(rows,1) if r[bucket]==label)
                taken.update(j for value,j in ranked[:n])
            ids=[j for j in all_ids if j not in taken]
            yield item(f"{bucket}별로 가장 {key} {outcome} {n}개를 빼고 나머지 {outcome} 합계",
                       sum(rows[j-1][outcome] for j in ids),ids)
        total=sum(r[outcome]*(factor if r[bucket]==A else 1) for r in rows)
        yield item(f"{bucket}이 {A}이면 {outcome}을 {factor}배로 하고 나머지는 그대로 두고 {outcome}을 합산해 줘.",
                   total,all_ids)
        total=sum(r[outcome]*(factor if r[work]>=threshold else 1) for r in rows)
        yield item(f"{work}이 {threshold} 이상이면 {outcome}을 {factor}배로 하고 나머지는 그대로 해서 {outcome} 총액",
                   total,all_ids)
        for tag,predicate in ((f"{work}이 {level}보다 적은",lambda r:r[work]<r[level]),
                              (f"{level}보다 {work}이 적은",lambda r:r[work]<r[level]),
                              (f"{work}이 {threshold} 이상인",lambda r:r[work]>=threshold),
                              (f"{work}이 {threshold}보다 큰",lambda r:r[work]>threshold)):
            picked=[j for j,r in enumerate(rows,1) if predicate(r)]
            yield item(f"{tag} 기록의 {outcome} 합계",sum(rows[j-1][outcome] for j in picked),picked)
        lo,hi=threshold-1,threshold+1
        ids=[j for j,r in enumerate(rows,1) if not lo<=r[work]<hi]
        yield item(f"{work}이 {lo} 이상이고 {hi} 미만인 건은 제외하고 몇 건이야?",len(ids),ids)
        ids=[j for j,r in enumerate(rows,1) if r[bucket] in (A,B) and r[work]>=threshold]
        yield item(f"{bucket}이 {A} 또는 {B}인 항목 중 {work}이 {threshold} 이상인 것은 몇 건?",len(ids),ids)
        for q in [
            f"{bucket}별로 {outcome}의 수수료 차감 후 합계",
            f"{bucket}마다 가장 큰 {level} 하나를 버리고 {outcome} 합계",
            f"{A}이면 {outcome}을 {factor}배로 하고 나머지는 모르겠어. 전체 {outcome} 합계",
            f"{work}이 {threshold} 이상이고 {bucket}이 {A}이거나 {level}이 7 이상이면 몇 건?",
            f"{bucket}이 {A} 또는 {work}이 2 이상이고 {level}이 4 이상이면 몇 건?",
            f"{bucket}이 {A}이고 {work}이 2 이상인 상품 중 진품만 몇 건?",
            f"{bucket}이 {A}인 사람 중 일부만 골라서 {outcome}의 중앙값",
            f"{bucket}이 {A}인 기록의 {outcome} 총액을 구하고 계좌로 보내 줘.",
        ]:
            yield item(q,None,None)


def main():
    tally=Counter()
    bad=[]
    cases=[]
    for q,data,draft,value,ids in probes():
        result=answer(q,data,draft=draft)
        cases.append((q,data,draft))
        if result["status"]=="SOLVED":
            assert verify(q,data,result,draft=draft)
            key="correct" if result["value"]==value and result["selected"]==ids else "wrong"
        else:
            key="required_hold" if ids is None else "excess"
        tally[key]+=1
        if key in ("excess","wrong") and len(bad)<12:
            bad.append([key,q,result.get("reason"),value,result.get("value"),result.get("selected")])
    emit("crosscheck",counts=tally,bad=bad)
    compare(cases,web_engine())
    if "--strict" in sys.argv:
        assert not bad


if __name__=="__main__":
    assert __debug__
    main()
