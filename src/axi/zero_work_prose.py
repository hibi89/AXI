"""Normalize style only. Preserve evidence and reject unsupported conditions."""
import re
from .zero_work_schema import UNIT_RE,KEY,need

# The same rules are shipped with the browser. Every deletion is visible in
# the interpretation and must precede any relevant condition or be a closing.
GREETING=r"^(?:(?:안녕(?:하세요|하십니까)?|안녕하세요|안녕하신가요|좋은\s*(?:아침|하루)입니다|반갑습니다|고생\s*많으세요|부탁드려요|혹시|실례지만|저기요|감사합니다|please|hello|hi)[,.!?\s]+\s*){1,4}"
# Restrict politeness recognition to a complete request verb. Do not strip
# action words, such as a request to send or publish results.
CLOSE=(r"(?:어떻게\s*계산해야\s*하나요|부탁드립니다|부탁드리겠습니다|궁금합니다|"
       r"(?:확인해|계산해|정리해|구해|찾아|알려|보여|말해|집계해|세어|합산해|더해)(?:\s*주시겠어요|\s*주시겠습니까|"
       r"\s*주실\s*수\s*(?:있을까요|있나요|있습니까)|\s*주실래요|\s*주시면\s*(?:됩니다|감사하겠습니다|고맙겠습니다|좋겠습니다|좋겠어요|도와드릴\s*수\s*있습니다)))"
       r"[.!?]*$")
INTRO=(r"^(?:[가-힣A-Za-z]{1,14}\s+){0,4}?(?:메모를\s*(?:봤습니다|확인했습니다|읽었습니다)|"
       r"업무를\s*담당하고\s*있습니다|관련\s*질문입니다|관련\s*문의입니다|자료를\s*확인했습니다|"
       r"업무\s*요청입니다|작업\s*중입니다|도움이\s*필요합니다|확인\s*부탁드립니다|자료입니다|대장입니다|기록입니다|명부입니다|명단입니다|주문서야)[.!?]\s*")
TOPIC=(r"^(?:분야\s+)?(?:[가-힣A-Za-z]{2,12}\s+){0,2}?[가-힣A-Za-z]{1,16}?"
       r"(?:\s*분야에서|\s*업무에서|\s*기록에서|\s*경기에서|\s*대회에서|\s*현장에서|\s*시설의|\s*장부에서|\s*일지에서|\s*자료에서|\s*관련해서|\s*관련하여)\s+")
ANNOTATION=r"(?<![a-zA-Z0-9가-힣_])("+KEY+r")\s*\(("+UNIT_RE+r")\)"
QUOTED=r"[‘'“\x22]([A-Za-z가-힣][A-Za-z가-힣0-9_]{0,47})[’'”\x22]"
META=r"(?:작성|정리|작업|검토)\s*중인\s+(?=메모|문서|자료|명부|대장)"
DUP=(r"^(?:한|두|세|네|다섯|여러|몇)\s*번\s*(?:뽑혀도|있어도|나와도|나오더라도|기록돼도|등장해도|신청해도|등록해도)\s*"
     r"같은\s*(?:사람|항목|업체|고객|팀|이름)(?:은|는)?\s*한\s*번(?:씩)?만(?:이야|입니다|세어|세어줘|세어\s*줘)?[.!,]\s*")
ALERT=(r"오늘|내일|작년|올해|지난|기간|전용|반품|아침|저녁|새벽|오전|오후|밤|(?:^|[가-힣])만(?:$|\s)|"
       r"해당|평일|주중|주말|필터|조건|미만|초과|정상|여부|국내|제외|빼|선택|관련자|"
       r"하지만|대신|우선|아닌|외의|추가|없|오직|하고|또는|혹은|하면서|이거나|중에서|고객만|최근|"
       r"(?:^|\s)\S+(?:인|하는|한|된|했던|동안|당일|년|월|일|별|내의|대상|이후|이전|부터|까지)(?=\s|$)")


def style():
    return dict(greeting=GREETING,close=CLOSE,intro=INTRO,topic=TOPIC,annotation=ANNOTATION,
                quoted=QUOTED,alert=ALERT,meta=META,dup=DUP)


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
    for pattern in (GREETING,INTRO,TOPIC):
        m=re.match(pattern,text,re.I)
        if (m and not spans(m[0],vocab)
                and not re.search(BLOCK+"|"+ALERT+"|"+UNSUPPORTED,re.sub(META,"",m[0]),re.I)):
            text=text[m.end():].strip()
    m=re.match(DUP,text)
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
    return text.strip()
