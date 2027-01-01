"""AX ZERO. Discover a read-only record processing rule from a work request."""
import argparse
import json
import sys
from .task import parse,canonical
from .zero_work_learn import compile_rules,execute
from .zero_work_model import proposal_prompt,resolve
from .zero_work_read import extract
from .zero_work_schema import inputs,normalize,table,profile,need,hold,Hold,equal

VERSION = "AX ZERO 1.6"
TITLES = {"median":"중앙값","sum":"합계","count":"해당 건수","distinct":"중복을 뺀 개수","min":"최솟값","max":"최댓값","list":"대상 행 번호"}
OPS = {"eq":"=", "ne":"≠", "ge":"≥", "gt":">", "lt":"<", "le":"≤"}
LINKS = {"all":"필수","any":"하나 이상","exclude":"제외"}


class Session:
    """A read-only, in-memory rule. Never accept executable state from a saved file."""
    def __init__(self, question, records=None, *, model=None, draft=None, _reading=None):
        self.question,raw=inputs(question,records)
        self.schema,self.rows=normalize(raw)
        need(model is None or draft is None,"candidate")
        self.profile=profile(self.schema,self.rows)
        self.model="off"
        self.draft=draft
        if model is not None:
            need(_reading is None,"model")
            from .model import ModelError
            message=proposal_prompt(self.question,self.profile)
            try:
                self.draft=model.generate(message)
                if self.draft is None:
                    self.draft={}
                self.model="received"
            except (OSError,ModelError,TimeoutError,ValueError,RecursionError):
                self.model="unavailable"
                self.draft=None
        self.reading=None
        try:
            self.guide=extract(self.question,self.schema,self.rows)
            need(_reading is None,"model")
        except Hold as err:
            if (model is None and _reading is None) or str(err) not in ("coverage","meaning"):
                raise
            try:
                new,self.reading=resolve(self.question,self.schema,self.rows,model,_reading)
            except Hold:
                raise err
            except (OSError,RuntimeError,TimeoutError,ValueError,RecursionError):
                raise Hold("model") from None
            self.guide=extract(new,self.schema,self.rows)
            valid=[r for r in self.guide["facts"] if r["field"]==self.reading["field"]]
            need(len(valid)==1 and valid[0]["value"] in self.reading["allow"] and
                 valid[0]["group"]=="all","model")
            valid[0]["source"]=self.reading["phrase"]
        self.audit=compile_rules(self.guide,self.schema,self.draft,self.profile)
        self._sealed=canonical([self.schema,self.guide,self.audit["program"],self.reading])

    def apply(self, records=None):
        try:
            need(self._sealed==canonical([self.schema,self.guide,self.audit["program"],self.reading]),"unverified")
            if records is None:
                rows=self.rows
            else:
                schema,rows=normalize(table(records))
                need(equal(schema,self.schema),"schema")
            if self.reading:
                # Correlated model judgments are not independent source evidence.
                r=self.reading
                return {**hold("model"),"suggestion":r,
                        "message":"‘"+r["phrase"]+"’를 ‘"+r["allow"][0]+"’로 읽었습니다. 표의 정확한 값으로 조건을 확인해 주세요."}
            outcome=execute(self.guide,self.audit["program"],rows)
            return dict(status="SOLVED",**outcome)
        except Hold as error:
            return hold(error)

    def certificate(self):
        output=self.apply()
        if output["status"]!="SOLVED":
            return output
        return parse(canonical(dict(version=VERSION,question=self.question,schema=self.schema,
                   guide=self.guide,audit=self.audit,model=self.model,reading=self.reading,rows=len(self.rows),records=self.rows,**output)))


def proposal_from_text(question,records):
    """A second written policy can act as the untrusted draft."""
    q,raw=inputs(question,records)
    schema,rows=normalize(raw)
    terms=extract(q,schema,rows)
    need("plan" not in terms,"candidate")
    out=dict(mode=terms["mode"],target=terms["target"],all=[],any=[],exclude=[])
    symbols=dict(eq="=",ne="!=",ge=">=",gt=">",le="<=",lt="<")
    for item in terms["facts"]:
        out[item["group"]].append([item["field"],symbols[item["op"]],item["value"]])
    return out


def no_records(value):
    return value is None or (isinstance(value,str) and len(value)<=160000 and not value.strip())


def looks_like_table(text):
    lines=text.splitlines()
    return len(lines)>2 and (any(sum(s in line for line in lines)>1 for s in ("\t","|",",")) or any(line.strip()[:1].isdigit() for line in lines[1:]))


def answer(question, records=None, *, model=None, draft=None, compare=None):
    try:
        from .zero_match_read import detect
        if no_records(records) and detect(question):
            from .zero_match import answer_match
            return answer_match(question,draft=draft,model=model,compare=compare)
        from .zero_order_read import is_sequence
        if no_records(records) and is_sequence(question) and not looks_like_table(question):
            from .zero_order import answer_order
            if compare is not None:
                need(draft is None and model is None and type(compare) is str,"candidate")
                draft={"order":[w.strip() for w in compare.replace("→",",").split(",")]}
            return answer_order(question,draft=draft,model=model)
        from .zero_policy_read import detect as is_policy
        if no_records(records) and is_policy(question) and not looks_like_table(question):
            from .zero_policy import answer_policy
            return answer_policy(question,draft=draft,model=model,compare=compare)
        if compare is not None:
            need(model is None and draft is None,"candidate")
            _,raw=inputs(question,records)
            draft=proposal_from_text(compare,raw)
        return Session(question,records,model=model,draft=draft).certificate()
    except Hold as error:
        return hold(error)


def verify(question, records, result, *, draft=None):
    """Recompute from original data, not the submitted tree. No model requests."""
    try:
        if type(result) is dict and result.get("kind")=="policy" and no_records(records):
            from .zero_policy import verify_policy
            return verify_policy(question,result,draft)
        if type(result) is dict and result.get("kind")=="match" and no_records(records):
            from .zero_match import verify_match
            return verify_match(question,result,draft)
        if type(result) is dict and result.get("kind")=="order" and no_records(records):
            from .zero_order import verify_order
            return verify_order(question,result,draft=draft)
        if type(result) is not dict or result.get("status")!="SOLVED":
            return False
        given=result["audit"]["proposal"] if draft is None else draft
        if given is None and result["audit"]["decision"]=="invalid":
            given={}
        fresh=Session(question,records,draft=given,_reading=result.get("reading")).certificate()
        if result["model"] not in ("off","received","unavailable"):
            return False
        # Request origin is metadata, not a verified identity.
        fresh["model"]=result["model"]
        return equal(fresh,result)
    except (KeyError,TypeError,ValueError,RecursionError,OverflowError):
        return False


def explain(result):
    if result.get("kind")=="policy":
        from .zero_policy import explain_policy
        return explain_policy(result)
    if result.get("kind")=="match":
        from .zero_match import explain_match
        return explain_match(result)
    if result.get("kind")=="order":
        from .zero_order import explain_order
        return explain_order(result)
    if result["status"]=="HOLD":
        return "판단 보류 · "+result["message"]
    g=result["guide"]
    audit=result["audit"]
    value=result["value"]
    if type(value) is dict:
        text=", ".join(f"{k} {v:,}" for k,v in value.items())
    else:
        text=", ".join(map(str,value)) if type(value) is list else f"{value:,}"
    unit=result["schema"].get(g["target"],{}).get("unit","") if g["mode"] in ("sum","max","min","median") else ""
    out=[(g["target"]+" "+("목록" if g["mode"]=="list" and g["target"] else TITLES[g["mode"]])).strip()+" · "+(text or "없음")+unit,
         f"전체 {result['rows']}행 중 {len(result['selected'])}행 선택",
         "행 번호 · "+(", ".join(map(str,result["selected"])) or "없음"),"","원문에서 확인한 조건"]
    if "reworded" in g:
        out.append("표기 정리 · "+g["reworded"])
    if "plan" in g:
        out.append("  묶음 처리 · "+g["plan"]["source"])
    if any(f.get("complement") for f in g["facts"]):
        out.append("  두 조건을 모두 만족할 때만 제외합니다. 아래는 포함할 조건입니다.")
    for d in g["definitions"]:
        out.append("  "+d["term"]+" · "+d["meaning"])
    for r in g["facts"]:
        out.append("  "+LINKS[r["group"]]+" · "+r["field"]+" "+OPS[r["op"]]+" "+str(r["value"])+"  ←  "+r["source"]+" "+r.get("negative_source",""))
    out+=["",f"가상 기록 {audit['checks']}개 검산 · 분류 규칙 {audit['refinements']}회 보완"]
    if audit["batch_checks"]:
        out.append(f"묶음 계산 {audit['batch_checks']}종 교차 검산")
    if audit["counterexample"]:
        x=audit["counterexample"]
        out.append("이전 해석이 틀리는 예 · "+json.dumps(x.get("row",x.get("rows")),ensure_ascii=False))
        def say(v):
            return ("포함" if v else "제외") if type(v) is bool else str(v)
        out.append("  "+say(x["predicted"])+" → "+say(x["required"]))
    elif result["model"]=="unavailable":
        out.append("로컬 모델을 사용할 수 없어 원문 근거로만 계산했습니다.")
    elif audit["decision"]=="invalid":
        out.append("입력한 초안을 해석할 수 없어 원문 근거로만 계산했습니다.")
    out.append("원문의 뜻과 단위를 확인하세요. 실제 업무를 변경하지 않았습니다.")
    return "\n".join(out)


def main(argv=None):
    p=argparse.ArgumentParser(prog="axi zero work",description="자연어 업무 조건과 반례 검산")
    p.add_argument("question",nargs="?",help="규칙, 배정과 순서를 묻거나 표와 메모를 표준 입력으로 전달합니다.")
    p.add_argument("--json",action="store_true",help="검증 결과를 JSON으로 반환합니다.")
    p.add_argument("--model",help="선택한 로컬 Ollama 모델로 초안을 만듭니다.")
    p.add_argument("--compare",help="기존 조건, 순서, 배정 혹은 예·아니요 결론을 원문으로 검산합니다.")
    p.add_argument("--draft",help="검사할 초안 JSON. 코드를 실행하지 않습니다.")
    args=p.parse_args(argv)
    if sum(v is not None for v in (args.draft,args.compare,args.model))>1:
        p.error("choose one proposal source")
    try:
        text=sys.stdin.buffer.read(480001)
        need(len(text)<=480000,"size")
        content=text.decode("utf-8-sig")
        model=None
        if args.model:
            from .model import Ollama
            model=Ollama(args.model,limit=3,timeout=100)
        if args.draft is not None:
            need(len(args.draft)<10000,"candidate")
        draft=parse(args.draft) if args.draft is not None else None
        q,data=(args.question,content if content.strip() else None) if args.question else (content,None)
        result=answer(q,data,model=model,draft=draft,compare=args.compare)
        if result["status"]=="SOLVED" and not verify(q,data,result,draft=draft):
            result=hold("unverified")
    except Hold as error:
        result=hold(error)
    except (OSError,ValueError,TypeError,RecursionError):
        result=hold("input")
    print(canonical(result) if args.json else explain(result))
    return 0 if result["status"]=="SOLVED" else 3


if __name__=="__main__":
    raise SystemExit(main())
