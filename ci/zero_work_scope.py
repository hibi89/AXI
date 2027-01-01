"""Development diagnostics for non-canonical scopes. Held-out results stay frozen."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json
from axi.zero_work import answer,verify
from axi.zero_work_schema import normalize,Hold
from axi.zero_work_read import extract
from cases_r055 import rows,panel

RECORDS=[
    {"분류":"과일","등급":"금","판매":9,"재고":6,"금액":60,"단계":"보류"},
    {"분류":"곡물","등급":"은","판매":6,"재고":6,"금액":30,"단계":"게시"},
    {"분류":"과일","등급":"동","판매":3,"재고":9,"금액":10,"단계":"게시"},
    {"분류":"곡물","등급":"은","판매":10,"재고":7,"금액":90,"단계":"마감"},
    {"분류":"채소","등급":"동","판매":3,"재고":6,"금액":20,"단계":"게시"},
]
# Explicit test IDs are unrelated to job names.
EXERCISES=[
    ("분류가 채소인 상품 중에 등급이 동이면 몇 건이야?",[5]),
    ("재고보다 판매가 많은 상품은 몇 건이야?",[1,4]),
    ("판매보다 재고가 큰 건 몇 건이지?",[3,5]),
    ("재고보다 판매가 적은 것의 금액 합계",[3,5]),
    ("판매가 재고와 같은 것만 몇 건?",[2]),
    ("분류=채소인 기록이 몇 건인가요?",[5]),
    ("분류가 과일인 것은 세지 마. 판매가 6 이상인 항목은 몇 개야?",[2,4]),
    ("과일이고 동인 상품의 금액 총액",[3]),
    ("판매가 8 이상인 경우를 강세라고 할게. 강세는 몇 건이야?",[1,4]),
    ("이 표에서 인기란 판매가 6 이상인 항목을 뜻해. 인기 중 마감은 빼고 몇 건이야?",[1,2]),
    ("등급이 금 또는 은인 상품만 몇 개지? 마감은 빼고.",[1,2]),
    ("등급이 금 또는 은인 상품을 빼고 몇 개야?",[3,5]),
    ("분류가 과일이고 판매가 5 이하인 상품의 금액 합계",[3]),
    ("판매가 5 이하인 상품의 금액 합계",[3,5]),
    ("판매가 6 이상인 주문의 금액 합계가 궁금해.",[1,2,4]),
    ("곡물 주문에 한해서 판매가 7 미만인 게 몇 건이지?",[2]),
    ("판매가 적어도 6인 상품은 몇 건이지?",[1,2,4]),
    ("판매가 6을 넘지 않는 상품은 몇 건이야?",[2,3,5]),
    ("판매가 많은 상품 말고 과일 중 재고보다 판매가 적은 건 몇 건이야?",None),
    ("과일이고 판매가 재고보다 큰 것만. 조건은 따로 추가할게. 몇 건?",None),
    ("어제 판매가 6 이상인 것만 집계해 줘. 모두 몇 건이야?",None),
    ("판매가 6 이상인 것 중 말끔한 상품의 금액 합계",None),
    ("판매가 6 이상인 우량품의 금액 합계",None),
    ("판매가 6 이상인 미입금 건은 몇 건이야?",None),
    ("판매가 6 이상인 것들 중 반만 남겨서 금액을 합산해 줘.",None),
    ("금액이 10 이상인 상품 중 판매가 높은 몇 건을 보여 줘.",None),
    ("금액이 10 이상이고 분류가 없는 상품은 몇 건이야?",None),
    ("과일인 상품에서 판매가 6 이상인 것만 제외한 금액 합계",[3]),
    ("과일인 상품이거나 등급이 동이고 판매가 5 이하면 몇 건인가?",None),
    ("등급이 은이거나 분류가 과일이면서 판매가 6 이상이면 몇 건이지?",None),
    ("과일만 빼고 등급이 괜찮은 경우는 몇 건이야?",None),
    ("과일이 아닌 상품은 제외하지 말고 판매가 6 이상인 상품은 몇 건?",None),
    ("분류가 곡물인 상품 중 금액 합계와 판매 건수를 둘 다 알려 줘.",None),
    ("판매가 6 이하인 상품에서 최대 금액의 절반을 알려 줘.",None),
    ("판매가 6 이상이고 판매가 7 이상인 상품의 금액 합계",[1,4]),
    ("과일이나 곡물 중 게시인 상품만 몇 건이지?",[2,3]),
    ("금이랑 은은 제외하고 몇 건인지 알려줘.",[3,5]),
    ("분류가 과일인 상품이 아니면 세지 마. 몇 개야?",None),
    ("채소가 아닌 기록 중 판매가 6 이상인 상품의 수는?",[1,2,4]),
    ("판매가 6 이상이고 8 미만인 상품은 몇 개야?",[2]),
    ("판매가 6 이상이고 8 미만인 상품을 제외하고 몇 개야?",[1,3,4,5]),
    ("판매가 6 이상이고 재고가 7 이상인 상품은 빼고 나머지는 몇 개야?",[1,2,3,5]),
    ("금과 은을 제외하고 과일인 것 몇 개?",[3]),
    ("분류가 과일 또는 채소고 등급이 동인 상품의 금액 합계",[3,5]),
    ("과일 중 금액 60 이상은 제외하고 금액 합계",[3]),
    ("등급이 금인 것과 등급이 은인 것 중 판매가 6 이상인 것은 몇 건?",[1,2,4]),
    ("판매가 6 이상이고 등급이 금이거나 은인 것은 몇 개인가?",[1,2,4]),
    ("등급이 은인 것 대신 금인 것만 골라서 상품이 몇 개인지 알려줘.",None),
    ("판매가 재고보다 2 이상 많으면 몇 건이야?",[1,4]),
    ("분류가 과일인 상품의 판매를 금액과 합쳐 줘.",None),
]


def report(q,data):
    schema,normalized=normalize(data)
    try:
        extract(q,schema,normalized)
    except Hold as err:
        t=err.__traceback__
        while t:
            if t.tb_frame.f_code.co_name=="extract":
                f=t.tb_frame
                return [str(err),t.tb_lineno,f.f_locals.get("residual")]
            t=t.tb_next
    return []


def main():
    from collections import Counter
    tally=Counter()
    for i,(q,expected) in enumerate(EXERCISES):
        ans=answer(q,RECORDS)
        if ans["status"]=="SOLVED":
            assert verify(q,RECORDS,ans)
            key="ok" if ans["selected"]==expected else "wrong"
        else:
            key="held" if expected is None else "miss"
        if key in ("miss","wrong"):
            print("R001 "+json.dumps(dict(case="syntax",i=i,q=q,got=ans.get("selected"),
                                           wanted=expected,detail=report(q,RECORDS),code=key)))
        tally[key]+=1
    print("R001 "+json.dumps(dict(case="diagnostic",counts=tally)))
    if "--strict" in sys.argv:
        assert tally["wrong"]==0
    if "--trace" in sys.argv:
        for name,q,s,f in panel():
            data=rows(s,f,-1)
            raw={k.split("(")[0]:k for k in f}
            data=[{raw[k]:v for k,v in r.items()} for r in data]
            trace=report(q,data)
            if trace:
                print("R001 "+json.dumps(dict(case="trace",name=name,detail=trace)))


if __name__=="__main__":
    main()
