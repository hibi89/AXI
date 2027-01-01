"""Natural request routing and verified execution of stored decision trees."""
import re
from .zero_work_schema import inputs,normalize,Hold
from .zero_work_read import extract
from .zero_work_learn import execute
from .task import digest,require
from .desk_repair import TEXT

def route(q,file="",tests="",model=""):
    q=q.strip()
    if re.fullmatch(TEXT,q):return "edit"
    if tests.strip() or re.search(r"예시대로|예시에 맞게|함수|곱하기로|더하기로|빼기로",q) and re.search(r"고쳐|바꿔|수정해|변경해",q):
        return "repair"
    if str(file).lower().endswith(".py") and re.search("고쳐|바꿔|수정해|변경해",q):return "repair"
    if "거래처" in q and "전표" in q:return "repair" if str(file).lower().endswith(".py") else "settle"
    if re.search(r"요약|번역해|정리해서 써|초안|작성해|설명해|문장을 다듬|검토해|추천해|안내문|문안|설명문|리뷰해",q) or (
            model and not file and not re.search(r"[?？]|합계|합산|세어|몇 |순서|배정|연결|알려|계산|골라|뽑아",q)):
        return "draft"
    return "work"

def use_tree(q,data,record):
    # Resolve column names and units afresh. No cached outputs are read.
    require(record.get("kind")=="work" and data.strip(),"새 표와 기존 검산 기록이 필요합니다.")
    try:
        text,raw=inputs(q,data)
        schema,rows=normalize(raw)
        require(schema==record["schema"],"표의 열, 자료형 또는 단위가 바뀌었습니다.")
        guide=extract(text,schema,rows)
        require(digest(guide)==digest(record["guide"]),"현재 표에서 조건의 뜻이 달라졌습니다.")
        # execute checks every path against direct predicate evaluation and
        # checks aggregation by a second implementation, including batch plans.
        outcome=execute(guide,record["program"],rows)
    except (Hold,KeyError,IndexError,TypeError,RecursionError) as e:
        raise ValueError("이 자료에서는 이전 조건을 확인할 수 없습니다. 새 업무로 검토하세요.") from e
    import json
    display=json.dumps(outcome["value"],ensure_ascii=False)
    msg=f"{text}\n결과  {display}\n전체 {len(rows)}행 중 {len(outcome['selected'])}행 선택\n"
    msg+="선택한 행  "+(", ".join(map(str,outcome["selected"])) or "없음")
    msg+="\n승인된 분류 규칙을 불러와 각 행의 원문 조건 및 합계를 다시 대조했습니다."
    return dict(**outcome,rows=len(rows),schema=schema,guide=guide,model="off",tree=digest(record["program"])),msg
