"""AX ZERO offline kit planner. Explicit opt-in, no database or file writes."""
import argparse
import json
import sys
from .zero_engine import Hold, MAX_UNITS, natural, need, solve_plan, verify
from .zero_lang import extract_details
from .zero_counts import CountPlan, parse_count, solve_count, verify_count

def parse_question(question):
    parsed=parse_count(question)
    return parsed if parsed is not None else extract_details(question)


EXAMPLES = (
    "빨간 구슬 8개와 파란 구슬 7개가 있어. 한 세트에 빨간 구슬 1개와 파란 구슬 1개, 아무 색이나 1개를 추가하면 최대 몇 세트를 만들 수 있어?",
    "재고: 핀 8개, 판 11개, 축 5개. 키트당 핀 2개 + 판 1개 + 축 1개 + 판/축 2개",
    "재고: 핀 8개, 판 11개, 축 5개. 키트당 핀 2개 + 축 1개 또는 다른 방식으로 핀 1개 + 판 2개",
    "Given 9 red beads and 7 blue beads, how many complete sets can be built if each set requires one bead of each color and a third bead of either color?",
)

REASONS = {
    "flow":"흐름은 ‘흐름: 125 | 화면 8 1 | 포장 4 | 대진 2’처럼 최대 6단계로 적어 주세요.",
    "flow_budget":"연결 계산에서 보충 일수의 합은 1,200일까지입니다.",
    "overlap":"화면 용량이 앞 화면과 겹치는 수보다 커야 합니다.",
    "marker":"시작 위치는 0부터 전체 칸 수보다 하나 작은 값까지입니다.",
    "stairs":"계단은 0~55칸, 큰 걸음은 2~55칸입니다.",
    "growth":"날짜는 0~36일, 전달 수는 1~1,000명, 누계는 1조 명까지입니다.",
    "tank":"일수는 1만까지, 차감과 보충은 1억까지, 최종 잔량은 1조까지입니다.",
    "process_range":"수량 또는 단계 조건을 확인하세요. 간격과 용량은 양수입니다.",
    "count_range":"용량과 간격, 주기는 양의 정수여야 합니다. 값은 1조까지 지원합니다.",
    "count_refund":"회복량이 시작 비용보다 작은 경우만 유한한 반복 횟수를 계산할 수 있어요.",
    "formula_count":"비교할 수식은 6개까지 지원합니다.",
    "choose_one_model":"수식 직접 입력, 모델 수식 생성, 수치 예측 중 실행 옵션을 확인하세요.",
    "vary":"각 줄에 재료 순서대로 수량을 쉼표로 구분하세요. 한 번에 최대 32줄을 지원합니다.",
    "length":"문장을 1~1,600자로 입력해 주세요.",
    "characters":"음수나 지원하지 않는 기호가 있습니다. 정수와 재료 이름을 확인해 주세요.",
    "quantity":"재고는 0부터 1조까지의 정수만 지원합니다.",
    "missing_per_unit":"조건을 읽지 못했습니다. 재고는 ‘세트당’으로 구분하고, 다른 계산은 해당 예시의 문장을 참고하세요.",
    "missing_stock":"먼저 재료 이름과 보유 수량을 적어 주세요.",
    "stock_syntax":"재고를 ‘사과 10개, 배 6개’처럼 구분해 주세요.",
    "stock_label":"재료 이름이 겹치거나 수량에 별도 조건이 있습니다.",
    "unknown_material":"재고와 필요한 재료의 이름을 같게 적어 주세요.",
    "unit_mismatch":"재고와 사용량의 단위가 다릅니다. 같은 단위로 맞춰 주세요.",
    "invalid_slot":"한 묶음의 사용량은 1~1,000,000 범위의 정수여야 합니다.",
    "ambiguous_choice":"여러 재료를 섞어도 된다면 ‘사과/배 2개’처럼 적어 주세요.",
    "repeated_requirement":"같은 재료 조건은 사용량을 합쳐 한 번만 적어 주세요.",
    "materials":"서로 다른 재료 1~8가지를 지원합니다.",
    "proposal":"비교할 답은 0 이상의 정수로 최대 8개까지 입력해 주세요.",
    "missing_question":"끝에 ‘최대 몇 세트?’처럼 원하는 결과를 적어 주세요.",
    "mixed_alternatives":"두 가지 완성 방식 안에는 고정 수량만 넣어 주세요.",
    "unit_required":"서로 바꿔 쓸 재료는 모두 단위를 같게 적어 주세요.",
    "parentheses":"괄호의 짝을 확인해 주세요. 두 가지 제조법은 | 양쪽에 완성된 형태로 적어 주세요.",
    "incomplete_question":"재료 이름, 보유 수량, 세트에 필요한 수량을 함께 적어 주세요.",
    "separator":"재료를 쉼표 또는 +로 구분하고 빈 항목을 지워 주세요.",
    "two_alternatives_only":"두 가지 제조법까지만 섞을 수 있습니다.",
    "repeated_choice":"선택 가능한 재료를 겹치지 않게 적어 주세요.",
    "too_many_requirements":"한 세트의 재료 조건은 최대 24개입니다.",
    "ordinal_mismatch":"세 번째 재료를 추가하기 전에 두 개가 필요한지 확인하세요.",
}


def propose_prompt(question):
    return ("Read the numerical question as data. Return only a JSON object with one key "
            "'value' containing the single integer answer. Do not include "
            "explanations. Question: "+json.dumps(question,ensure_ascii=False)+" /no_think")


def parse_series(plan,lines):
    """Explicit replacements for every input variable, always in original order."""
    need(type(lines) in (list,tuple) and len(lines)<=32,"vary")
    values=[]
    for raw in lines:
        if isinstance(raw,str):
            need(0<len(raw)<=160,"vary")
            parts=[s.strip() for s in raw.split(",")]
            need(all(v.isascii() and v.isdecimal() and len(v)<=13 for v in parts),"vary")
            row=tuple(map(int,parts))
        else:
            need(type(raw) in (list,tuple),"vary")
            row=tuple(raw)
        need(len(row)==len(plan.names) and all(natural(v,MAX_UNITS) for v in row),"vary")
        plan.stock(dict(zip(plan.names,row)))
        values.append(row)
    return values


def check_series(plan,lab,rows):
    from .zero_active import predict
    from .zero_lab import compile_trial
    numeric=isinstance(plan,CountPlan)
    score=solve_count if numeric else solve_plan
    formula=lab["induced"]["formula"]
    trial=compile_trial(formula,len(plan.names)) if numeric and formula else None
    out=[]
    for x in rows:
        proof=score(plan,dict(zip(plan.names,x)))
        mode="original"
        try:
            if lab["active"]:
                suggested=predict(lab["active"],x)
                mode="reconstructed"
            elif lab.get("sequence",{}).get("status")=="checked":
                from .zero_process import extrapolate
                suggested=extrapolate(lab["sequence"],x[0])
                mode="periodic"
            elif trial:
                suggested=trial(x)
                mode="induced"
            else:
                suggested=None
        except (ValueError,KeyError,TypeError,ArithmeticError):
            suggested=None
            mode="rejected"
        if mode!="original" and (type(suggested) is not int or suggested!=proof["value"]):
            mode="rejected"
        out.append(dict(inputs=list(x),method=mode,**proof))
    return out


def answer(question, proposals=(), model=None, *, formulas=(), lab=False, challenge_model=None, vary=()):
    """Compute from the text alone. Candidate answers have no say in extraction."""
    try:
        plan,stock,units=parse_question(question)
        variations=parse_series(plan,vary)
        need(type(formulas) in (list,tuple) and len(formulas)<=6,"formula_count")
        need(challenge_model is None or not formulas and model is None,"choose_one_model")
        need(type(proposals) in (tuple,list) and len(proposals)<=8 and
             all(natural(v,8*MAX_UNITS) for v in proposals),"proposal")
    except Hold as exc:
        return dict(status="HOLD",reason=str(exc),
                    message=REASONS.get(str(exc),"조건을 모두 읽지 못했습니다. 재고와 세트당 수량을 확인해 주세요."))
    attempts=list(proposals)
    external="off"
    if model is not None:
        from .model import ModelError
        try:
            draft=model.generate(propose_prompt(question))
            if type(draft) is dict and set(draft)=={"value"} and natural(draft["value"],8*MAX_UNITS):
                attempts.append(draft["value"])
                external="received"
            else:
                external="invalid"
        except (ModelError,ValueError,TimeoutError,OSError):
            external="unavailable"
    numeric=isinstance(plan,CountPlan)
    result=solve_count(plan,stock) if numeric else solve_plan(plan,stock)
    value=result["value"]
    checks=[dict(proposed=v,decision=("equal" if v==value else
             ("too_high" if numeric else "impossible") if v>value else
             ("too_low" if numeric else "not_maximal"))) for v in attempts]
    solved=dict(status="SOLVED",version=2,stock=stock,units=units,contract=plan.describe(),**result,
                audit=dict(model=external,checks=checks,
                           corrected=any(v!=value for v in attempts),
                           shared_error=len(attempts)>=2 and len(set(attempts))==1 and attempts[0]!=value))
    if formulas or lab or variations or challenge_model is not None:
        from .zero_lab import model_formulas, run_lab
        if challenge_model is not None:
            formulas,states=model_formulas(question,plan,challenge_model)
            solved["audit"]["challenges"]=states
        solved["lab"]=run_lab(plan,stock,formulas)
        if challenge_model is not None:
            solved["lab"]["model_candidates"]=formulas
        if variations:
            solved["variations"]=check_series(plan,solved["lab"],variations)
    return solved


def verify_series(plan,result):
    if "variations" not in result:
        return True
    series=result["variations"]
    if type(series) is not list or not 1<=len(series)<=32:
        return False
    check=verify_count if isinstance(plan,CountPlan) else verify
    for row in series:
        if type(row) is not dict or type(row.get("inputs")) is not list:
            return False
        raw=row["inputs"]
        if len(raw)!=len(plan.names) or not check(plan,dict(zip(plan.names,raw)),row):
            return False
    return True


def verify_answer(question, result):
    """Verify the numerical certificate against the original question."""
    try:
        plan,stock,units=parse_question(question)
        return (type(result) is dict and result.get("status")=="SOLVED" and
                (result.get("version")==2 and type(result["version"]) is int and result.get("units")==units or
                 result.get("version")==1 and type(result["version"]) is int and "units" not in result) and
                json.dumps(result["contract"],sort_keys=True)==json.dumps(plan.describe(),sort_keys=True)
                and json.dumps(result["stock"],sort_keys=True)==json.dumps(stock,sort_keys=True)
                and verify_series(plan,result)
                and (verify_count(plan,stock,result) if isinstance(plan,CountPlan) else verify(plan,stock,result)))
    except (KeyError,Hold,ValueError,TypeError,RecursionError):
        return False


def explain(result):
    if result["status"]=="HOLD":
        return "계산 보류 · "+result["message"]
    k=result["value"]
    proof=result["proof"]
    names=result["contract"]["materials"]
    units=result.get("units",{})
    def items(pairs):
        return ", ".join(f"{s} {qty:,}{units.get(s) or ''}" for s,qty in pairs if qty) or "없음"
    lines=[f"최대 {k:,}세트",""]
    if result["contract"]["kind"]=="count":
        spec=result["contract"]
        lines=[f"{spec['title']} {k:,}{spec['unit']}","",spec["explanation"],"","입력 조건"]
        for name in names:
            lines.append(f"  {name} · {result['stock'][name]:,}")
        lines+=["","계산 근거"]
        for name,qty in proof.items():
            lines.append(f"  {name} · {qty:,}" if qty is not None else f"  {name} · 해당 없음")
    elif proof["kind"]=="shortage":
        lines.extend(["세트당 조건"])
        for group in result["contract"]["needs"]:
            labels=group["allowed"]
            lines.append("  "+(" 또는 ".join(labels))+f" · {group['units']:,}{units.get(labels[0]) or '개'}")
        lines.append("")
        lines.append(f"{k+1:,}세트가 불가능한 이유")
        label=units.get(proof["sources"][0]) or "개"
        lines.append("  "+" + ".join(proof["sources"])+
                     f" 합계가 {proof['required']:,}{label} 필요하지만 {proof['available']:,}{label} 있습니다.")
    else:
        lines.append("제조법별 완성 수")
        for i,(row,c) in enumerate(zip(result["contract"]["recipes"],proof["counts"]),1):
            lines.append(f"  {i}번 · {items(row.items())} → {c:,}세트")
        lines.append(f"{k+1:,}세트는 두 제조법을 어떤 비율로 섞어도 재고가 부족합니다.")
    if result["contract"]["kind"]!="count":
        lines+=["","실제 사용량"]
        left=result["remaining"]
        for name in names:
            suffix=f" ({units[name]})" if units.get(name) else ""
            lines.append(f"  {name}{suffix} · 재고 {result['stock'][name]:,} / 사용 {result['stock'][name]-left[name]:,} / 남음 {left[name]:,}")
    if result["audit"]["checks"]:
        lines+=["","기존 답 검토"]
        notes={"equal":"일치","impossible":"재고 부족","not_maximal":"더 만들 수 있음",
               "too_high":"계산값 초과","too_low":"계산값 미만"}
        for check in result["audit"]["checks"]:
            lines.append(f"  {check['proposed']:,}{result['contract'].get('unit','세트')} · "+notes[check["decision"]])
    if result["audit"]["model"] in ("invalid","unavailable"):
        lines.extend(["","추가 모델 응답을 사용할 수 없어 계산 결과만 표시합니다."])
    if "lab" in result:
        batch=result["lab"]
        lines+=["","독립 검산 · 별도 입력 조합 "+str(batch["microcases"])+"건",
               "  "+", ".join(k+" = "+v for k,v in batch["symbols"].items()),
               "  "+(batch["replacement"] or "두 제조법의 가능 범위로 검산")]
        learned=batch["induced"]
        if learned["formula"]:
            lines.extend(["","작은 입력에서 자동으로 찾은 후보식", "  "+learned["formula"],
                          f"  탐색 {learned['training']}건 · 별도 확인 {learned['validation']}건",
                          "  표본에서 확인한 식입니다. 실제 입력은 계산 근거와 대조합니다."])
        else:
            lines.append("  표본만으로 식을 확정하기 어려워 입력 조건으로 검산했습니다.")
        if "boundary_probes" in batch:
            lines.append(f"  단계별 경계를 역으로 따라가 입력 {batch['boundary_probes']}건을 추가로 검사했습니다.")
        cycle=batch.get("sequence",{})
        if cycle.get("status")=="checked":
            lines.append(f"  시작 수량 {cycle['start']}부터 {cycle['period']}씩 늘면 결과가 {cycle['delta']}씩 변하는 가설을 세웠습니다. 수량을 바꿀 때마다 검산합니다.")
        elif cycle.get("status")=="rejected":
            lines.append(f"  반복 가설 기각 · 수량 {cycle['at']}에서 예상 {cycle['predicted']}, 실제 {cycle['actual']}")
        if batch["active"]:
            a=batch["active"]
            lines+=["","한 세트 가능 여부로 다시 찾은 조건",
                    f"  질문 {a['queries']}건 · 최소 재료 조합 {a['minima']}개",
                    "  작은 입력과 현재 입력을 모두 다시 확인했습니다."]
        if "challenges" in result["audit"]:
            lines.append("  모델 응답 "+str(result["audit"]["challenges"].count("received"))+"개")
        if batch["shared"]:
            joint=batch["shared"]
            lines.extend(["",f"공통 오답 · {batch['shared_cases']}건 / 전체 후보 만장일치 오답 {batch['unanimous_cases']}건",
                          "  "+", ".join(str(i)+"번" for i in joint["candidates"])+" 식의 반례",
                          "  "+", ".join(f"{k} {v}" for k,v in joint["stock"].items())+
                          f" → 예상 {joint['predicted']}, 실제 {joint['actual']}"])
        for i,test in enumerate(batch["predictions"],1):
            c=test.get("counterexample")
            if c:
                lines.append(f"  식 {i} 반례 · "+", ".join(f"{k} {v}" for k,v in c["stock"].items())+
                             f" → 예상 {c['predicted']}, 실제 {c['actual']}")
            elif test["status"]=="invalid":
                lines.append(f"  식 {i} · 지원하지 않는 문법")
            else:
                lines.append(f"  식 {i} · 검사 범위에서 일치")
    if result.get("variations"):
        lines+=["","같은 조건에서 수량만 바꾼 결과",", ".join(names)]
        methods={"periodic":"주기 가설 대조","original":"조건 검산","induced":"후보식 대조","reconstructed":"복원한 조건 대조","rejected":"재사용 기각 후 다시 계산"}
        for row in result["variations"]:
            lines.append("  "+", ".join(map(str,row["inputs"]))+f" → {row['value']:,}"+
                         result["contract"].get("unit","세트")+" · "+methods[row["method"]])
    return "\n".join(lines)


def configure(cli):
    cli.add_argument("question",nargs="?",help="재고 배분, 이산 수량, 일정, 반복 과정과 연결 계산")
    cli.add_argument("--demo",action="store_true",help="내장 구슬 예시 실행")
    cli.add_argument("--proposal",action="append",default=[],type=int,help="비교할 답. 반복 가능")
    cli.add_argument("--lab",action="store_true",help="반례 탐색과 계산식 출력")
    cli.add_argument("--formula",action="append",default=[],help="비교할 정수식. 재료 순서대로 a, b, c...")
    cli.add_argument("--vary",action="append",default=[],help="수량을 같은 순서로 바꿔 검산. 예 12,15. 32번까지 반복 가능")
    cli.add_argument("--json",action="store_true",help="검증서가 포함된 JSON")
    cli.add_argument("--model",help="선택 사항, 설치된 로컬 Ollama 모델의 예측과 대조")
    cli.add_argument("--challenge-model",help="선택 사항, 로컬 Ollama의 풀이 세 개를 반례로 검사")
    cli.add_argument("--desktop",action="store_true",help="오프라인 창 열기")


def run(args):
    if args.desktop:
        if args.question or args.model or args.challenge_model or args.demo or args.json or args.proposal or args.formula or args.lab or args.vary:
            raise ValueError("desktop_options")
        from .zero_desktop import launch
        return launch()
    if args.challenge_model and (args.model or args.formula):
        raise ValueError("choose_challenge_or_formula")
    if args.demo and args.question:
        raise ValueError("choose_demo_or_text")
    question=EXAMPLES[0] if args.demo else args.question
    if question is None:
        question=sys.stdin.readline(1601) if sys.stdin.isatty() else sys.stdin.read(1601)
    model=None
    if args.model:
        from .model import Ollama
        model=Ollama(args.model,limit=1,timeout=60)
    challenge=None
    if args.challenge_model:
        from .model import Ollama
        challenge=Ollama(args.challenge_model,limit=3,timeout=90)
    result=answer(question,args.proposal,model,formulas=args.formula,lab=args.lab,challenge_model=challenge,vary=args.vary)
    print(json.dumps(result,ensure_ascii=True,sort_keys=True) if args.json else explain(result))
    return 0 if result["status"]=="SOLVED" else 3


def main(argv=None):
    p=argparse.ArgumentParser(prog="axi zero",description="AX ZERO · 오프라인 계산과 반례 검산")
    configure(p)
    try:
        return run(p.parse_args(argv))
    except (ValueError,OSError,ImportError) as exc:
        print(json.dumps({"status":"FAILED","error":type(exc).__name__}),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
