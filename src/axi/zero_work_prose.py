"""Normalize style only. Preserve evidence and reject unsupported conditions."""
import re
from .zero_work_schema import UNIT_RE,KEY,need

# The same rules are shipped with the browser. Every deletion is visible in
# the interpretation and must precede any relevant condition or be a closing.
GREETING=r"^(?:(?:동료|여러분|담당자님|선생님|팀원들|안녕(?:하세요|하십니까)?|안녕하세요|안녕하신가요|좋은\s*(?:아침|하루)입니다|반갑습니다|고생\s*많으세요|부탁드려요|혹시|실례지만|저기요|감사합니다|please|hello|hi)[,.!?\s]+\s*){1,4}"
# Restrict politeness recognition to a complete request verb. Do not strip
# action words, such as a request to send or publish results.
CLOSE=(r"(?:어떻게\s*계산해야\s*하나요|부탁드립니다|부탁드리겠습니다|궁금합니다|"
       r"(?:확인해|계산해|정리해|구해|찾아|알려|보여|말해|집계해|세어|합산해|더해)(?:\s*줄래요?|\s*주시겠어요|\s*주시겠습니까|"
       r"\s*주실\s*수\s*(?:있을까요|있나요|있습니까)|\s*주실래요|\s*주시면\s*(?:됩니다|감사하겠습니다|고맙겠습니다|좋겠습니다|좋겠어요|도와드릴\s*수\s*있습니다)))"
       r"[.!?]*$")
INTRO=(r"^(?:[가-힣A-Za-z]{1,14}\s+){0,4}?(?:메모를\s*(?:봤습니다|확인했습니다|읽었습니다)|"
       r"정리해\s*보자|확인해\s*보자|살펴보자|(?:명부|자료|메모|표|문서|대장|기록|장부|목록)(?:야|예요|이에요|입니다)|업무를\s*담당하고\s*있습니다|관련\s*질문입니다|관련\s*문의입니다|자료를\s*확인했습니다|"
       r"업무\s*요청입니다|작업\s*중입니다|도움이\s*필요합니다|확인\s*부탁드립니다|자료입니다|대장입니다|기록입니다|명부입니다|명단입니다|주문서야)[.!?]\s*")
TOPIC=(r"^(?:분야\s+)?(?:[가-힣A-Za-z]{2,12}\s+){0,2}?[가-힣A-Za-z]{1,16}?"
       r"(?:\s*메모에서|\s*메모에\s*따르면,?|\s*기록에\s*따르면,?|\s*자료를\s*보면,?|\s*업무에\s*대해,?|\s*분야에서|\s*업무에서|\s*기록에서|\s*경기에서|\s*대회에서|\s*연습에서|\s*축제에서|\s*실습에서|\s*모임에서|\s*행사에서|\s*수업에서|\s*기록\s*표에서|\s*현장에서|\s*시설의|\s*장부에서|\s*일지에서|\s*자료에서|\s*관련해서|\s*관련하여)\s+")
ANNOTATION=r"(?<![a-zA-Z0-9가-힣_])("+KEY+r")\s*\(("+UNIT_RE+r")\)"
QUOTED=r"[‘'“\x22]([A-Za-z가-힣][A-Za-z가-힣0-9_]{0,47})[’'”\x22]"
META=r"(?:작성|정리|작업|검토)\s*중인\s+(?=메모|문서|자료|명부|대장)"
DUP=(r"^(?:한|두|세|네|다섯|여러|몇)\s*번\s*(?:뽑혀도|있어도|나와도|나오더라도|기록돼도|등장해도|신청해도|등록해도)\s*"
     r"같은\s*(?:사람|항목|업체|고객|팀|이름)(?:은|는)?\s*한\s*번(?:씩)?만(?:이야|입니다|세어|세어줘|세어\s*줘)?[.!,]\s*")
SOURCE=(r"^(?:분야\s+(?:[가-힣A-Za-z]{2,14}\s+){0,3}?[가-힣A-Za-z]{2,14}에서|"
        r"(?:(?:다음|아래|업무|이|그|해당)\s*)?(?:메모|기록|문서|자료|표)(?:에서|에\s*따르면,?|를\s*보면,?))\s*")
COLUMNS=r"^(?:메모에서\s+|표에서\s+)?("+KEY+r"(?:\s*,\s*"+KEY+r"){1,10})\s+열을\s*기준으로\s+"
# These phrasings imply all rows only for one explicitly named numeric column.
DIRECT=(r"^("+KEY+r")(?:이|가|의)?\s+(?:가장\s*(?:낮은|높은|큰|작은)\s*값|최댓값|최솟값|최대값|최소값|중앙값)"
        r"(?:이|은|을|를|는|가)?(?:\s*하나만)?(?:\s*(?:부탁해요?|알려|말해|구해|확인해|계산해|보여|찾아|궁금해|얼마|뭐)(?:줘|봐|주세요|야|지|인가요)?)*[.!?]*$")
MEASURE=r"\s*몇\s*("+UNIT_RE+r")(?:이야|야|이지|인가요|일까|이니|인지|이냐|이에요|예요|인가|인가요|야)?[.!?]*$"
SAME=r"^같은\s*(?:사람|명칭|내역|이름|항목|업체|팀|기록)(?:은|는)?\s*하나로\s*(?:쳐|치자|봐|세어|보고|봐줘|보자|셉니다)[.!]\s*"
ALL=r"^(?:메모\s+)?전\s+(구간|시간대|범위|회차|부문|기간|지점)(?:의|에서)\s+"
COUNT_HEAD=(r"("+KEY+r")(의\s*수를?\s*(?:알려줘|세어|확인해|구해)|만\s*세어(?:줘|\s*줘)?)")
COUNT_NOUN=("제품","장비","기기","품목","건","내역","상품","자재","물품","기록","항목","작품","목록","신청","장치")
ORDER_ITEM=(r"(?<=\S)\s+것부터\s*(?:볼게요|보자|봅니다|살펴보자|볼게)[.!]\s*")
RESTRICT=(r"어제|내일|오늘|모레|작년|올해|지난|주초|월초|연초|주말|월말|연말|최근|이달|평일|주중|휴일|"
          r"어젯밤|오전|오후|이번\s*(?:주|달|분기|월)|다음\s*(?:주|달|분기|월)|금주|금년|금일|평소|기간")
SCOPE=(r"^(?:[가-힣]{1,12}\s+){0,3}[가-힣]{1,20}만\s+(?:자료|메모|명단|장부|대장|기록|표|목록|일지)"
       r"(?:입니다|이야|야|예요|에서|에\s*따르면|을\s*보면|를\s*보면|이며|인데|이고)")
ALERT=(RESTRICT+r"|전용|반품|아침|저녁|새벽|오전|오후|밤|(?:^|[가-힣])만(?:$|\s)|"
       r"해당|평일|주중|주말|필터|조건|미만|초과|정상|여부|국내|해외|지역별|최신|한정|제외|빼|선택|관련자|이전|이후|외부|내부|평균|오직|주요|마감|긴급|초기|무료|유료|비공개|이상|미만|보다|상위|하위|"
       r"하지만|대신|우선|아닌|외의|추가|없|오직|하고|또는|혹은|하면서|이거나|중에서|고객만|최근|"
       r"(?:^|\s)\S+(?:인|하는|한|된|했던|동안|당일|년|월|일|별|내의|대상|이후|이전|부터|까지)(?=\s|$)")


# Framing with no effect on which rows qualify. Require a full syntactic
# match. A named label, timeframe, quantity or imperative may not vanish.
PLAIN_OPEN=(r"^(?:(?:이번\s+)?(?:표본|출품작|자료|제품|항목|결과|기록|목록|신청자)\s+중(?:에서)?\s+"
            r"|[가-힣]{1,14}(?:마다|별로)\s+(?:측정치|수치|값|관측값|기록|데이터)(?:가|이)\s*있(?:어요|어|습니다)[.!]\s*"
            r"|[가-힣]{1,14}(?:에|에게|에다)\s+(?:보낼|전달할|제출할)\s+(?:자료|표|통계|메모)(?:인데|입니다)[,.!]\s*)")
GLOBAL=r"^(?:기록된|적힌|입력된|측정된|표의|표에\s*있는)\s+("+KEY+r")\s*(?:값|수치)?\s*중(?:에서)?\s+(최솟값|최댓값|최소값|최대값|중앙값)"
GROUP_TRAILER=(r"[.!]\s*(?:전부\s*합친\s*값|전체\s*합계|전체\s*값)\s*말고\s*각각\s*"
               r"(?:알려|보여|구해|적어|말해)(?:\s*줘|주세요|줘요)[.!?]*$")
INTERIOR_BY=r"^([^.!?;]+?(?:인\s*(?:건|기록|행|경우|항목)(?:에\s*한해서|만)?|인|만|중에서|중에|의))\s+("+KEY+r")(별로|별|마다)\s+"
REPORT_SUM=r"^총\s+("+KEY+r"?)(?:을|를)?\s*(?:계산해|계산하여|합산해|알려|보여|구해)(?:\s*(?:줘|주세요|줘요))?[.!?]*$"


def style():
    return dict(opening=PLAIN_OPEN,globalvalue=GLOBAL,interior=INTERIOR_BY,groupend=GROUP_TRAILER,totalof=REPORT_SUM,greeting=GREETING,close=CLOSE,intro=INTRO,topic=TOPIC,annotation=ANNOTATION,
                quoted=QUOTED,alert=ALERT,restrict=RESTRICT,scope=SCOPE,meta=META,dup=DUP,same=SAME,source=SOURCE,columns=COLUMNS,
                direct=DIRECT,measure=MEASURE,allrows=ALL,counthead=COUNT_HEAD,nouns=COUNT_NOUN,ordered=ORDER_ITEM)


def plain(text,schema,rows):
    from .zero_work_read import spans,BLOCK,UNSUPPORTED
    vocab=set(schema)|{v for row in rows for v in row.values() if type(v) is str}

    def unquote(m):
        return m[1] if m[1] in vocab else m[0]

    def unit(m):
        need(m[1] in schema and schema[m[1]]["unit"]==m[2],"unit")
        return m[1]

    text=re.sub(QUOTED,unquote,text)
    text=re.sub(ANNOTATION,unit,text)
    text=re.sub(QUOTED,unquote,text)
    for pattern in (GREETING,INTRO,SOURCE,TOPIC,SOURCE,PLAIN_OPEN):
        m=re.match(pattern,text,re.I)
        if m is None:
            continue
        mentions=spans(m[0],vocab)
        # A neutral table introduction may repeat a numeric column.
        inside={s for a,b,s in mentions}
        repeated=(pattern==INTRO and bool(inside) and all(schema.get(w,{}).get("type")=="int" for w in inside)
                  and inside<={s for _,_,s in spans(text[m.end():],vocab)})
        if ((not mentions or repeated)
                and not re.search(BLOCK+"|"+ALERT+"|"+UNSUPPORTED,re.sub(META,"",m[0]),re.I)):
            text=text[m.end():].strip()
    need(not re.match(SCOPE,text),"coverage")
    m=re.match(GLOBAL,text)
    if m and schema.get(m[1],{}).get("type")=="int" and len(spans(m[0],vocab))==1:
        text="전체 "+m[1]+" "+m[2]+text[m.end():]
    from .zero_work_plan import BY
    m=re.match(BY,text)
    if m and schema.get(m[1],{}).get("type")=="text":
        end=re.search(GROUP_TRAILER,text)
        if end and not spans(end[0],vocab):
            text=text[:end.start()]+"."
    else:
        inner=re.match(INTERIOR_BY,text)
        if (inner and schema.get(inner[2],{}).get("type")=="text"
            and spans(inner[1],vocab) and not re.search(r"마다|별로|별\s|/|또는|거나|혹은|전체|제외|빼고|중복",inner[1])):
            text=inner[2]+inner[3]+" "+inner[1]+" "+text[inner.end():]
    m=re.match(COLUMNS,text)
    if m:
        fields=re.split(r"\s*,\s*",m[1])
        need(len(fields)==len(schema) and set(fields)==set(schema),"field")
        text=text[m.end():].strip()
    m=re.match(DUP,text) or re.match(SAME,text)
    if m and not spans(m[0],vocab) and re.search(r"중복|고유|서로\s*다른",text[m.end():]):
        text=text[m.end():].strip()
    m=re.search(CLOSE,text)
    if m and not spans(m[0],vocab):
        if m[0].startswith(("더해","합산해")):
            request=" 합산해줘."
        elif m[0].startswith("세어"):
            request=" 세어줘."
        elif m[0].startswith("보여"):
            request=" 보여줘."
        else:
            request=" 알려줘."
        text=text[:m.start()].strip()+request
    name=re.search(COUNT_HEAD,text)
    if name and name[1] in COUNT_NOUN and schema.get(name[1],{}).get("type")=="text":
        # A noun like "품목" can be both the title of a column and the object
        # being counted. A distinct count or another use of it is not implicit.
        if (not re.search(r"서로\s*다른|중복|고유|종류|별로|마다",text)
                and text.count(name[1])==1 and name[1] not in {v for r in rows for v in r.values()}):
            text=text[:name.start()]+"항목"+text[name.end(1):]
    order=re.search(ORDER_ITEM,text)
    if order and re.search(r"넘는|넘은|미만인|초과인|이상인|이하인",text[:order.start()]):
        text=text[:order.start()]+" 것 중에서 "+text[order.end():]
    m=re.match(ALL,text)
    if m and m[1] in schema and schema[m[1]]["type"]=="text":
        text="전체 "+text[m.end():]
    m=re.match(DIRECT,text)
    if m:
        found=spans(text,vocab)
        if len(found)==1 and found[0][0]==0 and schema.get(found[0][2],{}).get("type")=="int":
            text="전체 "+text
    m=re.search(MEASURE,text)
    if m and re.search(r"(?:가장|제일)\s*(?:많|큰|작|적|긴|짧|낮|높)|최[대댓소솟]값|중앙값|합계|총합",text[:m.start()]):
        seen={term for a,b,term in spans(text[:m.start()],vocab) if term in schema and schema[term]["type"]=="int"}
        if len(seen)==1:
            need(schema[next(iter(seen))]["unit"]==m[1],"unit")
            text=text[:m.start()].strip()+" 알려줘."
    return text.strip()
