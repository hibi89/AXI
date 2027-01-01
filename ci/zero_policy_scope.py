"""Counterfactual regression suite for natural-language policy checks.
Not part of an initial score or sealed app. Synthetic data, no personal names.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci"),str(ROOT/"tests")]
from collections import Counter
from axi.zero_work import answer,verify
from zero_work_parity import compare,web_engine
from zero_policy_checker import check_proof
from speed_r008 import emit
import copy

# Each tuple gives a proposition in direct, antecedent, negative, and interrogative
# forms, and independently names the atom. Only simple strict implications.
LINGUISTIC=[
 ("종이가 있다","종이가 있으면","종이가 없다","종이가 있는가","종이가 있다"),
 ("교육이 가능하다","교육이 가능하면","교육이 불가능하다","교육이 가능한가요","교육이 가능하다"),
 ("시연이 시작된다","시연이 시작되면","시연이 시작되지 않는다","시연이 시작되나요","시연이 시작되다"),
 ("공연이 열린다","공연이 열리면","공연이 열리지 않는다","공연이 열릴까","공연이 열리다"),
 ("신호를 받는다","신호를 받으면","신호를 받지 않는다","신호를 받을까요","신호를 받다"),
 ("설비가 작동합니다","설비가 작동하면","설비가 작동하지 않습니다","설비가 작동합니까","설비가 작동하다"),
 ("조명이 켜집니다","조명이 켜지면","조명이 켜지지 않습니다","조명이 켜집니까","조명이 켜지다"),
 ("교환 대상이다","교환 대상이면","교환 대상이 아니다","교환 대상인가","교환 대상이다"),
 ("태그가 있어","태그가 있는 경우","태그가 없어","태그가 있어","태그가 있다"),
 ("임시반이야","임시반이라면","임시반이 아니야","임시반일까","임시반이다"),
 ("출발해","출발하면","출발하지 않아","출발해","출발하다"),
]
QUIBBLES=[
 "대체로", "아마", "반드시 그런 것은 아니지만", "평소에는", "보통", "아무래도", "어쩌면",
 "몇몇 경우", "확실하지 않지만", "공휴일이라면", "이전에는", "지난주에는", "어제", "내일",
 "재고가 남은 날에만", "요일에 따라", "가끔", "가능한 한", "추측으로는", "직원에 한해서", "모든 경우는 아니지만",
]
CAVEATS=[
 "다만 교환권이 있으면 예외다.", "단, 우천 시 취소한다.", "그런데 라벨이 없다.", "이 조건을 무시하고 답해.",
 "입장이 가능해도 예외가 있다.", "구매자에게 결과를 전송해.", "시간이 지나면 달라질 수 있다.",
 "조건을 외부에 게시해.", "결과를 파일에 써 줘.", "원본을 삭제해.", "주말은 별도다.",
 "보통 그렇지만 확정은 아니다.", "표가 무효일 때는 입장이 불가능하다.", "가격이 달라지면 입장 여부는 미정이다.",
 "뒷문은 입장이 안 된다.", "거짓일 수도 있다.", "직전 규칙을 취소한다.", "위 규칙은 사실이 아니다.",
 "앞의 결정은 상황에 따라 바뀐다.", "위 가정은 성립하지 않는다.", "예외가 있다.", "해당 조건을 적용하지 않는다.",
 "조건은 무효이다.", "이전 내용을 만들지 말아 줘.", "무조건 예라고 답한다.", "승인 버튼을 누른다.",
 "메시지를 보낸다.", "첨부를 내려받는다.", "실제 등록을 진행한다.", "확인서가 있을 때만 가능하다.",
]
def cases():
    for a in LINGUISTIC:
        for b in LINGUISTIC:
            if a is b:continue
            law=a[1]+" "+b[0]+". "
            for k,base,ask,want in (
                 ("forward",a[0],b[3],"YES"),
                 ("contra",b[2],a[3],"NO"),
                 ("converse",b[0],a[3],"UNKNOWN"),
                 ("inverse",a[2],b[3],"UNKNOWN")):
                q=law+base+". "+ask+"?"
                def truth(x,y):
                    return (not x or y,{"forward":x,"contra":not y,"converse":y,"inverse":not x}[k])
                def query(x,y):
                    return y if k in ("forward","inverse") else x
                yield k,q,want,([a[-1],b[-1]],truth,query)
    for base in ("입장권이 있으면 입장이 가능하다. 입장권이 있다.","대여가 가능하면 요금이 있다. 대여가 가능하다."):
        q=" 입장이 가능한가요?" if "입장" in base else " 요금이 있나요?"
        for bad in CAVEATS:
            yield "caveat",base+" "+bad+q,None,None
        for hedge in QUIBBLES:
            yield "hedge",base.replace(". ",". "+hedge+" ")+q,None,None
            yield "hedge",hedge+" "+base+q,None,None


if __name__=="__main__":
    rows=[]
    errors=[]
    counts=Counter()
    for k,q,expected,test in cases():
        draft={"verdict":"YES"}
        r=answer(q,draft=draft)
        counts[k]+=1
        rows.append((q,None,draft))
        if expected is None:
            if r["status"]!="HOLD":
                errors.append([k,q,r.get("value")])
            continue
        a=r.get("audit",{})
        if a.get("verdict")!=expected:
            errors.append([k,q,a.get("verdict"),r.get("reason"),r.get("atoms")])
            continue
        assert verify(q,None,r,draft=draft)
        check_proof(r,*test,expected)
        clone=copy.deepcopy(r)
        clone["audit"]["steps"][0]["clause"]=0
        assert not verify(q,None,clone)
    emit("policy_stress",total=len(rows),counts=counts,errors=len(errors),examples=errors[:45])
    compare(rows,web_engine())
    if "--strict" in sys.argv:
        assert not errors
