"""Read operations that span records. No source IDs, data labels or generated code."""
import re
from .zero_work_schema import need

# Capture a grouping column and optional rank removal, or a conditional
# contribution. Pass the remaining words through the ordinary constraint reader.
WORD = r"([가-힣A-Za-z][가-힣A-Za-z0-9_]{0,23}?)"
NUMBER = r"(하나|한|두|세|네|다섯|여섯|일곱|여덟|[1-8])"
NUMERALS = dict(하나=1,한=1,두=2,세=3,네=4,다섯=5,여섯=6,일곱=7,여덟=8)
BY = r"^(?:각\s*)?"+WORD+r"\s*(?:별로|마다|별|각자|각각)(?:\s+|,\s*)"
TRIM = (r"^(?:가장|제일)\s*(낮은|작은|적은|높은|많은|큰)\s+"+WORD+
        r"(?:을|를)?\s*"+NUMBER+r"\s*(?:건|개|줄|행|명|번)?(?:씩)?(?:을|를)?\s*"
        r"(?:버리고|빼고|제외하고|떼고|뺀\s*뒤|제거한\s*뒤|제거하고)\s*,?\s*")
REV_TRIM=(r"^"+WORD+r"(?:이|가)\s*(?:가장|제일)\s*(낮은|작은|적은|높은|많은|큰|오래\s*걸린|긴|짧은)(?:\s*기록)?\s*"
          +NUMBER+r"\s*(?:건|개|줄|행|명|기록)?(?:씩)?(?:은|는|을|를)?\s*"
          r"(?:버리고|빼고|제외하고|떼고|뺀\s*뒤|제거한\s*뒤|제거하고)\s*,?\s*")
TIE_END=r"[.]\s*(?:동점|동률|같은\s*값)(?:이|일)?(?:면|때)\s*(?:앞(?:에\s*있는)?|먼저\s*(?:나온|적힌))\s*(?:행|줄)(?:부터|을(?:\s*먼저)?)\s*(?:빼|제외해|빼줘|뺀다|제외해줘|제외합니다)[.!?]*$"
SCALE = (r"^([^.!?;,\n]{1,90}?)(?:으로\s*가면|로\s*가면|이라면|라면|이면|일\s*때|인\s*경우|\s+경우)(?:에는|는|만)?\s+"
         +WORD+r"(?:을|를|은|는)?\s+(?:원래\s*(?:금액|값|수량)의\s*)?"+NUMBER+r"\s*배(?:로)?\s*(?:치고|하고|계산하고|계산해\s*주시고|계산해|적용하고|변경하고|잡고|(?=,))\s*,?\s*"
         r"(?:나머지|그\s*외|다른\s+"+WORD+r")(?:에는|는|은)?\s*(?:그대로|원래대로)(?:\s*해서|\s*두고|\s*두어|\s*두자|\s*두면|\s*유지한\s*상태에서|\s*유지하고|\s*적용해서|\s*계산해\s*주시면\s*좋겠습니다)?[.,]?\s+")
ORDER = r"^(?:남은|남는|나머지)(?:\s+|의\s+)"
SINGLE = r"(?:\.\s*)?전체\s*합계\s*하나(?:면\s*돼|만\s*알려\s*줘|면\s*됩니다)[.!?]?$"


def syntax():
    return dict(by=BY,trim=TRIM,revtrim=REV_TRIM,tie=TIE_END,scale=SCALE,order=ORDER,single=SINGLE,numerals=NUMERALS)


def number(word):
    return NUMERALS[word] if word in NUMERALS else int(word)


def prepare(q,schema,rows,read):
    by=re.match(BY,q)
    scale=re.match(SCALE,q)
    if not by and not scale:
        return q,None
    if by:
        key=by[1]
        if re.match(r"(?:명부|대장|목록|자료|보고서|일지)(?:야|입니다)[.!]",q[by.end():]):
            return q,None
        need(key in schema and schema[key]["type"]=="text","field")
        rest=q[by.end():]
        take=re.match(TRIM,rest) or re.match(REV_TRIM,rest)
        if take:
            direction_word,rank=take[1],take[2]
            if take.re.pattern==REV_TRIM:
                direction_word,rank=rank,direction_word
            direction="min" if direction_word in ("낮은","작은","적은","짧은") else "max"
            need(rank in schema and schema[rank]["type"]=="int","field")
            tag=dict(op="trim",by=key,rank=rank,direction=direction,n=number(take[3]),
                     source=q[:by.end()+take.end()].strip())
            rest=re.sub(ORDER,"",rest[take.end():],count=1)
            rest=re.sub(TIE_END,"",rest)
            rest=re.sub(SINGLE,"",rest)
        else:
            tag=dict(op="group",by=key,source=by[0].strip())
    else:
        fact=read(scale[1]+"인 기록이 몇 건이야?",schema,rows)
        need(fact["mode"]=="count" and len(fact["facts"])==1 and not fact["definitions"],"logical")
        gate=fact["facts"][0]
        need(gate["group"]=="all" and not gate["negative"],"logical")
        need(scale[4] in (None,gate["field"]),"field")
        multiplier=number(scale[3])
        need(multiplier>=2,"number")
        tag=dict(op="scale",rank=scale[2],gate=gate,n=multiplier,source=scale[0].strip())
        rest=q[scale.end():]
        from .zero_work_prose import REPORT_SUM
        requested=re.fullmatch(REPORT_SUM,rest)
        if requested and requested[1] in schema and requested[1]==tag["rank"]:
            rest=requested[1]+" 합계"
    return "전체 "+rest,tag


def validate(guide,tag):
    if tag:
        need(guide["mode"] in ("count","distinct","sum","min","max","median"),"action")
        if tag["op"] in ("scale","trim"):
            need(guide["target"]==tag["rank"] and guide["mode"]=="sum" and not guide["facts"],"action")
        guide["plan"]=tag
    return guide
