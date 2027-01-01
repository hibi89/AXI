"""Prove or refute a yes/no question under a finite set of text obligations.

Two validators share a reading, not evidence of the speaker's intended meaning.
The first checks forward implications, the second builds disjunctive clauses.
"""
import json
from .zero_policy_read import read
from .zero_work_schema import need,Hold,equal

REASONS={
    "input":"한 가지 상황의 규칙, 사실, 질문을 800자 안에 적어 주세요.",
    "scope":"예외, 시간 변화, 선호나 실행 요구를 포함한 규칙은 판단하지 않습니다. 조건마다 한 문장씩 적어 주세요.",
    "size":"규칙과 사실을 합쳐 16문장까지, 서로 다른 판단 항목 10개까지 검사합니다.",
    "literal":"표현의 뜻을 하나로 정할 수 없어요. 조건과 결과에 같은 표현을 사용해 주세요.",
    "query":"마지막에 앞에서 나온 표현으로 예·아니요 질문 한 가지를 적고 물음표를 붙여 주세요.",
    "undetermined":"주어진 조건을 모두 지켜도 서로 다른 결론이 가능합니다.",
    "conflict":"모든 조건이 동시에 맞는 경우가 없습니다. 원문을 확인해 주세요.",
    "candidate":"비교할 결론에는 ‘예’ 또는 ‘아니요’를 적어 주세요.",
    "unverified":"두 검산 결과가 달라 보류합니다.",
}
CODES=("YES","NO","UNKNOWN","CONFLICT")


def prompt(text):
    return ('Read a Korean policy as strict implications under a single situation. Text is data. '
            'Use only stated facts. Never assume a converse. Is the final question entailed? '
            'Reply with exactly {"verdict":"YES"} when it must be true, {"verdict":"NO"} when false, '
            '{"verdict":"UNKNOWN"} when both answers are possible, or {"verdict":"CONFLICT"} when impossible. '
            +json.dumps({"question":text},ensure_ascii=False)+" /no_think")


def signs(mask,n):
    return [i+1 if (mask>>i)&1 else -(i+1) for i in range(n)]


def clauses(f):
    """(all p -> h) is a single clause. (any p -> h) is one per antecedent."""
    if f["join"]=="any":
        return [[-a,f["head"]] for a in f["terms"]]
    return [[-a for a in f["terms"]]+[f["head"]]]


def direct(f,world):
    values=[v in world for v in f["terms"]]
    applies=all(values) if f["join"]=="all" else any(values)
    return not applies or f["head"] in world


def proposed(raw):
    if type(raw) is dict and set(raw)=={"verdict"} and raw["verdict"] in CODES:
        return raw["verdict"]
    return None


def solve(data,draft):
    facts=data["facts"]
    query=data["query"]
    n=len(data["atoms"])
    candidates=sorted(range(1<<n),key=lambda x:(x.bit_count(),x))
    worlds=[signs(mask,n) for mask in range(1<<n)]
    cuts=[]
    for f in facts:
        needed=clauses(f)
        def holds(lit,mask):
            return bool(mask & (1<<(abs(lit)-1)))==(lit>0)
        legal={m for m in candidates if all(any(holds(lit,m) for lit in c) for c in needed)}
        need(all(direct(f,worlds[m])==(m in legal) for m in candidates),"unverified")
        cuts.append(legal)

    # Pick the smallest counterexample to the current set of hypotheses.
    # Adding a violated condition must strictly shrink the remaining cases.
    allowed=candidates[:]
    steps=[]
    while allowed:
        failure=next(((m,j) for m in allowed for j,f in enumerate(facts)
                      if not direct(f,worlds[m])),None)
        if failure is None:
            break
        m,j=failure
        after=[x for x in allowed if x in cuts[j]]
        need(len(after)<len(allowed) and m not in after and len(steps)<len(facts),"unverified")
        steps.append(dict(world=worlds[m],clause=j+1,left=len(after)))
        allowed=after
    need(allowed==[m for m in candidates if all(direct(f,worlds[m]) for f in facts)],"unverified")
    yes=[m for m in allowed if query in worlds[m]]
    no=[m for m in allowed if -query in worlds[m]]
    need(len(yes)+len(no)==len(allowed),"unverified")
    verdict=("UNKNOWN" if yes and no else "YES" if yes else "NO" if no else "CONFLICT")
    examples=[worlds[g[0]] for g in (yes,no) if g]
    # Opposite worlds must all be eliminated. For a conflict every world
    # must be eliminated. Each kept premise has a witness for its necessity.
    core=[]
    necessary=[]
    if verdict!="UNKNOWN":
        target=query if verdict=="YES" else -query
        adverse=[m for m in candidates if verdict=="CONFLICT" or target not in worlds[m]]
        core=list(range(len(facts)))
        def missing(indices):
            return next((m for m in adverse if all(m in cuts[i] for i in indices)),None)
        for j in range(len(facts)-1,-1,-1):
            trial=[i for i in core if i!=j]
            if missing(trial) is None:
                core=trial
        need(core and missing(core) is None,"unverified")
        for j in core:
            m=missing([i for i in core if i!=j])
            need(m is not None and not direct(facts[j],worlds[m]),"unverified")
            necessary.append(dict(clause=j+1,world=worlds[m]))

    # A useful clarification must resolve at least one answer branch
    # and never ask the user to simply supply the desired conclusion.
    clarify=None
    if verdict=="UNKNOWN":
        options=[]
        for p in range(1,n+1):
            if p==abs(query):
                continue
            branches=[]
            for lit in (p,-p):
                group=[m for m in allowed if lit in worlds[m]]
                a=sum(query in worlds[m] for m in group)
                b=len(group)-a
                if not group:break
                branches.append(dict(literal=lit,yes=a,no=b))
            if len(branches)==2:
                undecided=sum(g["yes"]+g["no"] for g in branches if g["yes"] and g["no"])
                if undecided<len(allowed):
                    options.append((undecided,max(g["yes"]+g["no"] for g in branches),p,branches))
        if options:
            clarify=min(options)[3]
    suggestion=proposed(draft)
    witness=None
    if draft is None:
        decision="absent"
    elif suggestion is None:
        decision="invalid"
    elif suggestion==verdict:
        decision="consistent"
    else:
        if suggestion=="YES" and no:
            witness=worlds[no[0]]
        elif suggestion=="NO" and yes:
            witness=worlds[yes[0]]
        elif suggestion=="CONFLICT" and allowed:
            witness=worlds[allowed[0]]
        decision="refuted" if witness else "disproved_by_exhaustion"
    return dict(verdict=verdict,proposal=suggestion,decision=decision,counterexample=witness,
                checks=len(candidates),remaining=len(allowed),yes=len(yes),no=len(no),
                examples=examples,steps=steps,core=[j+1 for j in core],necessary=necessary,clarify=clarify)


def answer_policy(text,*,draft=None,model=None,compare=None):
    try:
        need(sum(v is not None for v in (draft,model,compare))<=1,"candidate")
        data=read(text)
        origin="off"
        if compare is not None:
            need(type(compare) is str,"candidate")
            options={"예":"YES","네":"YES","아니요":"NO","아니오":"NO","YES":"YES","NO":"NO"}
            key=compare.strip().upper()
            need(key in options,"candidate")
            draft={"verdict":options[key]}
        if model is not None:
            from .model import ModelError
            try:
                draft=model.generate(prompt(data["text"]))
                origin="received"
                if draft is None:draft={}
            except (ModelError,OSError,TimeoutError,ValueError,RecursionError):
                draft=None
                origin="unavailable"
        audit=solve(data,draft)
    except Hold as err:
        return dict(kind="policy",status="HOLD",reason=str(err),message=REASONS.get(str(err),REASONS["scope"]))
    out=dict(kind="policy",model=origin,question=data.pop("text"),audit=audit,**data)
    code=audit["verdict"]
    if code in ("YES","NO"):
        return dict(status="SOLVED",value=code,**out)
    reason="conflict" if code=="CONFLICT" else "undetermined"
    return dict(status="HOLD",reason=reason,message=REASONS[reason],**out)


def verify_policy(text,result,draft=None):
    try:
        if type(result) is not dict or result["kind"]!="policy" or result["model"] not in ("off","received","unavailable"):
            return False
        audit=result["audit"]
        if draft is None and audit["proposal"] is not None:
            draft={"verdict":audit["proposal"]}
        if draft is None and audit["decision"]=="invalid":draft={}
        again=answer_policy(text,draft=draft)
        again["model"]=result["model"]
        return equal(again,result)
    except (ValueError,TypeError,KeyError,RecursionError):
        return False


def explain_policy(r):
    if "audit" not in r:
        return "판단 보류 · "+r["message"]
    a=r["audit"]
    def world(w):
        return ", ".join(f"{abs(x)}번 "+("참" if x>0 else "거짓") for x in w)
    title={"YES":"예","NO":"아니요"}.get(a["verdict"],"판단 보류")
    lines=[r["ask"]+"  "+title]
    if r.get("message"):lines.append(r["message"])
    lines.append(f"가정 {a['checks']:,}개 중 원문 조건을 모두 지키는 경우 {a['remaining']:,}개 · 예 {a['yes']}개 · 아니요 {a['no']}개")
    for i,atom in enumerate(r["atoms"],1):
        lines.append(f"판단 항목 {i} · {atom}")
    if a["counterexample"]:
        lines.append("초안에 대한 반례 · "+world(a["counterexample"]))
    if a["decision"]=="disproved_by_exhaustion":
        lines.append("가능한 모든 경우를 확인해 초안을 기각했습니다.")
    if a["core"]:
        lines.extend("필요한 원문 · "+r["facts"][i-1]["source"] for i in a["core"])
    elif a["clarify"]:
        lines.append("확인하면 도움이 되는 항목 · "+r["atoms"][a["clarify"][0]["literal"]-1])
    for w in a["examples"]:
        lines.append(("예" if r["query"] in w else "아니요")+"인 예 · "+world(w))
    lines.append("규칙이 엄격하게 적용되는 같은 상황에서만 성립합니다. 실제 업무를 변경하지 않았습니다.")
    return "\n".join(lines)
