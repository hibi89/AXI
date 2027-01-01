"""Evidence for ordering named activities. These rules contain no activity names."""
import re
from .zero_work_schema import question,need,Hold

ATOM=r"[가-힣A-Za-z][가-힣A-Za-z0-9_]{0,22}"
ITEM="("+ATOM+"?)"
SUB=ITEM+r"(?:은|는|이|가|을|를)?"
OBJ=ITEM+r"(?:을|를|이|가|은|는)?"
SPACE=r"\s+"
# Use anchored patterns, not fuzzy search. A rule is accepted only when all
# matching readings agree on the relationship and the same names.
VERB=(r"(?:\s*(?:(?:진행|배치|시작|완료|처리|수행|마무리|시행|실시|시작할|해야|와야|가야|이어야|여야|둬야|끝내야|마쳐야)"
      r"(?:을|를|가|이|해|한다|합니다|해야|해야만|하자|할)?\s*)?"
      r"(?:할\s*수\s*있(?:어|고)|수\s*있어|해\s*주세요|해\s*줘|해라|할게|해요|해|하자|한다|해줘|하세요|주세요|줘|"
      r"시작한다|와야\s*해|와야\s*한다|와요|와|온다|오게|오세요|오도록|가야\s*해|가|간다|둬|둔다|두자|두세요|넣어|"
      r"된다|된다면|돼요|돼|합니다|이다|이야|야|입니다|예요|다|한다|할\s*것)?)?")
BEFORE=r"(?:먼저|앞(?:서|에)?|이전|전(?:에)?|앞쪽)"
AFTER=r"(?:나중(?:에)?|늦게|뒤(?:에)?|이후(?:에)?|후(?:에)?|다음(?:에)?|뒤쪽)"
FIRST=r"(?:맨\s*(?:먼저|앞|처음|처음에)|첫\s*(?:번째|순서|작업)|처음|시작)(?:에|로|으로)?"
LAST=r"(?:맨\s*(?:뒤|끝)|제일\s*(?:뒤|마지막|끝)|마지막|끝)(?:에|로|으로)?"
AT_ONCE=r"(?:바로|곧바로|즉시)"
STARTS=r"^(?:(?:각\s*)?(?:작업|일정|공정|순서|단계|항목|대상|과정|이름|발표자|참가자|팀|역할|후보|명단|목록)(?:들|명|목록)?(?:은|는|이|가|:|을|를)\s*)([^.!?\n;]+)[.!?\n;]\s*"
WANT=(r"^(?:오늘\s*|전체\s*|가능한\s*|유일한\s*|올바른\s*|최종\s*|모든\s*|이\s*|다음\s*|조건에\s*맞는\s*|맞는\s*|정확한\s*){0,3}"
      r"(?:(?:작업|진행|처리|배치|발표|실행|수행|방문|공정|촬영|일정|배송|출발|시작|공연|검사|단계|등장|업무|연주|준비|사람)(?:의)?\s*)?"
      r"(?:순서|차례|순번)(?:대로|는|가|를|로|만|이)?(?:\s*(?:어떻게|어떤|뭐|무엇|어떻게\s*되|어떻게\s*돼|정리해|구해|맞춰|찾아|정해|짜|알려|나열해|보여|배치해|말해|알려주실|확인해|알려줄|정할|적어|어떻게\s*되나))?"
      r"(?:\s*(?:줘|봐|주세요|줘요|주세요|줄래|줄래요|주라|주시겠어요|수\s*있어|수\s*있을까|돼|되나|되나요|되지|되죠|될까|일까|야|인가요|지|입니다|해|해줘|해\s*줘|일까요|일까|알려줘|부탁해|궁금해|뭐야))?$")
HINT=r"순서|차례|순번|먼저|마지막|직전|직후|나란히"
ROSTER_END=r"(?:이다|이야|입니다|예요)$"
STRIP=r"^(?:(?:그리고|또한|또|우선|단|참고로)\s+)?"
RESERVED="그다음 그뒤 앞 뒤 처음 끝 마지막 다음 바로 직후 직전 다음에 이전 이후 먼저 순서 차례 작업 나중 나중에 그거 그것 전부 나머지 모두 순번 조건 이제".split()
BAD=r"(?:안\s*하|못해|금지|필요\s*없|아니면|지\s*않|지\s*말|지\s*마|지\s*못|권장|가능하|결정해|보류해|제외|또는|아니면|혹은|거나|이나\s|보내\s*줘|취소해|실행해|삭제해|자동으로|발송해|말고|상관없이|같은\s*시간|동시|대신|하지\s*마|바꿔|되도록이면|가능하면|가급적|무시해|되면|일\s*경우|아마|추천|만약|해도\s*돼|괜찮|시각|아무|여러|[0-9]\s*(?:시|분|번|번째))"


def rules():
    s=SUB+SPACE
    v=OBJ+VERB
    lead=ITEM
    comp=ITEM+r"보다\s*"
    rules=[
        ("before",False,s+comp+BEFORE+VERB),
        ("before",True,s+comp+AFTER+VERB),
        ("before",True,comp+s+BEFORE+VERB),
        ("before",False,comp+s+AFTER+VERB),
        ("before",False,s+ITEM+r"\s*(?:전|이전|앞)(?:에|으로)?"+VERB),
        ("before",True,s+ITEM+r"\s*(?:후|이후|뒤|다음)(?:에|로)?"+VERB),
        ("before",True,lead+r"\s*(?:전에|이전에|앞에|에\s*앞서)\s+"+v),
        ("before",False,lead+r"\s*(?:후에|이후에|뒤에|이후|후|다음에)(?:는)?\s+"+v),
        ("before",False,s+r"(?:하고\s*나서|마치고|끝내고|한\s*뒤|마친\s*후|마친\s*뒤|완료한\s*후|끝낸\s*뒤|끝난\s*다음|끝난\s*뒤|끝나고|끝나면|끝나야|완료되면|완료돼야|완료된\s*후|끝나고\s*나서)\s+"+v),
        ("before",True,s+SUB+r"\s*(?:끝나야|완료되어야|완료돼야|마무리돼야|끝난\s*뒤|끝난\s*후(?:에)?|완료된\s*뒤|끝나고\s*나서)"+VERB),
        ("next",True,s+ITEM+r"\s*(?:직후|바로\s*뒤|바로\s*다음)(?:에|으로)?"+VERB),
        ("next",False,s+ITEM+r"\s*(?:직전|바로\s*앞)(?:에|으로)?"+VERB),
        ("next",False,lead+r"\s*(?:직후|바로\s*뒤|바로\s*다음)(?:에|에는)?\s+"+v),
        ("next",True,lead+r"\s*(?:직전|바로\s*앞)(?:에|에는)?\s+"+v),
        ("next",False,s+r"(?:끝나면|마치고|한\s*뒤|끝난\s*뒤)\s*"+AT_ONCE+SPACE+v),
        ("apart",False,ITEM+r"(?:와|과|하고|랑|이랑)\s+"+SUB+r"\s*(?:서로\s*)?(?:붙(?:으|이)면\s*안\s*(?:돼|된다)|떨어져\s*있어야\s*해|붙이지\s*마|연속이면\s*안\s*돼|연달아\s*오면\s*안\s*돼)"),
        ("adjacent",False,ITEM+r"(?:와|과|하고|랑|이랑)\s+"+SUB+r"\s*(?:서로\s*)?(?:붙여|붙어야\s*해|붙여\s*줘|연속으로\s*해|나란히\s*둬|연달아\s*와야\s*해)"),
        ("first",False,s+FIRST+VERB),
        ("last",False,s+LAST+VERB),
        ("first",False,FIRST+SPACE+v),
        ("last",False,LAST+SPACE+v),
        ("first",False,lead+r"부터\s*(?:시작해|시작하자|시작|해|한다)"),
        ("last",False,lead+r"(?:로|으로)\s*(?:마쳐|마무리해|끝내|끝내자|마친다)"),
        ("notfirst",False,s+FIRST+r"(?:이|가|은|는|으로)?\s*(?:아니야|아니다|오면\s*안\s*돼|안\s*돼|될\s*수\s*없어)"),
        ("notlast",False,s+LAST+r"(?:이|가|은|는|으로)?\s*(?:아니야|아니다|오면\s*안\s*돼|안\s*돼|될\s*수\s*없어)"),
    ]
    return [(op,reverse,"^"+pattern+"$") for op,reverse,pattern in rules]

def language():
    return dict(atom=ATOM,item=ITEM,start=STARTS,strip=STRIP,want=WANT,hint=HINT,bad=BAD,
                tail=ROSTER_END,reserved=RESERVED,rules=rules())


def is_sequence(text):
    return isinstance(text,str) and bool(re.search(r"순서|차례|순번",text))


def read(text):
    need(isinstance(text,str) and len(text)<=2400,"input")
    text=question(re.sub(r"\s*[\r\n]+\s*",". ",text.strip()))
    need(not re.search(BAD,text),"scope")
    body=text
    roster=[]
    start=re.match(STARTS,text)
    if start and re.search(r"[,·]",start[1]):
        items=re.sub(ROSTER_END,"",start[1]).strip()
        roster=[v.strip() for v in re.split("[,·]",items)]
        need(2<=len(roster)<=8 and len(set(roster))==len(roster),"names")
        need(all(re.fullmatch(ATOM,v) and v not in RESERVED for v in roster),"names")
        body=text[start.end():]
    patterns=rules()
    if roster:
        # With an explicit inventory, "종이" belongs to the name rather than "종" + 이.
        group="("+"|".join(sorted(roster,key=lambda x:-len(x)))+")"
        patterns=[(op,rev,p.replace(ITEM,group)) for op,rev,p in patterns]
    facts=[]
    names=[]
    queries=0
    for part in re.split("[.!?;,\n]+",body):
        part=re.sub(STRIP,"",part.strip(),count=1).strip()
        if not part:
            continue
        if re.fullmatch(WANT,part):
            queries+=1
            continue
        matched=set()
        for op,rev,pattern in patterns:
            m=re.fullmatch(pattern,part)
            if m:
                args=m.groups()[::-1] if rev else m.groups()
                matched.add((op,*args))
        need(len(matched)==1,"scope")
        op,*args=next(iter(matched))
        need(len(set(args))==len(args) and not set(args)&set(RESERVED),"names")
        facts.append(dict(op=op,names=args,source=part))
        for name in args:
            if name not in names:
                names.append(name)
    need(1<=queries<=2 and 1<=len(facts)<=18,"scope")
    names=roster or names
    need(2<=len(names)<=8,"names")
    return dict(text=text,items=names,facts=facts,declared=bool(roster))
