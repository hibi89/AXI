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
      r"(?:이루어져야\s*(?:하며|하고|합니다|해)|(?:해야|와야|가야|있어야|여야|이어야)\s*(?:하며|하고|해요|합니다|해)|할\s*수\s*있(?:어|고)|수\s*있어|해\s*주세요|해\s*줘|해라|할게|해요|해|하자|한다|해줘|하세요|주세요|줘|"
      r"시작한다|와야\s*해|와야\s*한다|와요|와|온다|오게|오세요|오도록|가야\s*해|가|간다|둬|둔다|두자|두세요|넣어|"
      r"된다|된다면|돼요|돼|합니다|이다|이야|야|입니다|예요|다|한다|할\s*것)?)?")
BEFORE=r"(?:먼저|앞(?:서|에)?|이전|전(?:에)?|앞쪽)"
AFTER=r"(?:나중(?:에)?|늦게|뒤(?:에)?|이후(?:에)?|후(?:에)?|다음(?:에)?|뒤쪽)"
FIRST=r"(?:맨\s*(?:먼저|앞|처음|처음에)|첫\s*(?:번째|순서|작업|째)|처음|시작)(?:에|로|으로)?"
LAST=r"(?:맨\s*(?:뒤|끝|마지막)|제일\s*(?:뒤|마지막|끝)|마지막|끝)(?:에|로|으로)?"
AT_ONCE=r"(?:바로|곧바로|즉시)"
STARTS=r"^(?:(?:각\s*)?(?:작업|일정|공정|순서|단계|항목|대상|과정|이름|발표자|참가자|팀|역할|후보|명단|목록|인원|사람|주자|지원자|작품|지점|방문지|장소|역할|경로|구간|요소|선수|순번|물품|물건|방문할 곳|표지판|팀원|단어|파일|문서|곡|출연자|공연자|선택지)(?:들|명|목록)?(?:은|는|이|가|:|을|를)\s*)([^.!?\n;]+)[.!?\n;]\s*"
WANT=(r"^(?:오늘\s*|전체\s*|가능한\s*|유일한\s*|올바른\s*|최종\s*|모든\s*|이\s*|다음\s*|조건에\s*맞는\s*|맞는\s*|정확한\s*){0,3}"
      r"(?:(?:[가-힣]{2,12}(?:로|길|장|소|관|점)\s+방문|(?:(?!(?:유료|무료|승인|보류|취소|오전|오후|시간|기간|우선|먼저|오늘|내일|인기|필요|나중|소요|조건|대상|지난|내부|외부|특별|일반|처음|마지막|사전|완료|신규|정상|지연|일부|항상|지정|일정|실제|다음|이전|필수|보안|날짜))[가-힣]{2,12}\s+)?(?:작업|진행|처리|배치|배열|작업장|회전|발언|진입|입장|퇴장|시작|상영|정리|공연|출연|설치|조립|제작|운반|이동|발표|등장|통과|오픈|등단|참여|출발|연주|구성|배열|배포|설명|보고|전시|낭독|등판|출전|접수|촬영|준비|대기|경기|추첨|개최|인사|주행|시연|읽기|만들기|방문)|들르는|발표|실행|수행|방문|공정|촬영|일정|배송|출발|시작|공연|검사|단계|등장|업무|연주|준비|사람)(?:의)?\s*)?"
      r"(?:순서|차례|순번)(?:대로|는|은|가|를|을|로|만|이)?(?:\s*좀)?(?:\s*(?:어떻게|어떤|뭐|무엇|어떻게\s*되|어떻게\s*돼|정리해|구해|맞춰|짚어|찾아|정해|짜|알려|나열해|보여|배치해|말해|알려주실|확인해|알려줄|정할|적어|어떻게\s*되는지\s*(?:도와|알려)|어떻게\s*되나))?"
      r"(?:\s*(?:줘|봐|주세요|줘요|주세요|줄래|줄래요|주라|주시겠어요|수\s*있어|수\s*있을까요|있을까|돼|되나|되나요|되지|되죠|될까|일까|야|인가요|지|입니다|해|해줘|해\s*줘|일까요|일까|알려줘|부탁해|궁금해|뭐야))?$")
HINT=r"순서|차례|순번|먼저|마지막|직전|직후|나란히"
ROSTER_END=r"(?:이다|이야|입니다|예요)$"
STRIP=r"^(?:(?:그리고|또한|또|우선|단|참고로)\s+)?"
RESERVED="그다음 그뒤 앞 뒤 처음 끝 마지막 다음 바로 직후 직전 다음에 이전 이후 먼저 순서 차례 작업 나중 나중에 그거 그것 전부 나머지 모두 순번 조건 이제 다음날 전체 첫째 그다음에 하나씩 여기 저기 모레 마지막에 전부 그 앞에 뒤에 즉시 먼저는 다음은".split()
BAD=r"(?:반대|거꾸로|감소|무관|중복|다른\s*방법|제한|빠른|늦은|반복|예외|필터|단축|토너먼트|빠지|뺀|삭제|역방향|가장|최대|최소|확률|나이순|오래된|가까운|제일\s*빠른|효율|가나다|시간순|거리순|역순|거꾸로|반대로|오름차순|내림차순|최적|가나다|무작위|무시|안\s*하|못해|금지|필요\s*없|아니면|지\s*않|지\s*말|지\s*마|지\s*못|권장|가능하|결정해|보류해|제외|또는|아니면|혹은|거나|이나\s|보내\s*줘|취소해|실행해|삭제해|자동으로|발송해|말고|상관없이|같은\s*시간|동시|대신|하지\s*마|바꿔|되도록이면|가능하면|가급적|무시해|되면|일\s*경우|아마|추천|만약|해도\s*돼|괜찮|시각|아무|여러|[0-9]\s*(?:시|분|번|번째))"


LABEL=r"^(?:(?:말투\s+(?:짧은\s*구어체|자연스러운\s*동료\s*사이의\s*부탁|정중한\s*업무\s*요청|메신저|구어체|존댓말|반말))\s*[.:,]\s*)?질문(?:\s*[:：]\s*|\s+)"
# A bare comma roster is distinct from a list of statements only when each
# element consists of a single name, and the body contains named relations.
BARE=r"^("+ATOM+r"(?:\s*[,·]\s*"+ATOM+r"){1,7})[.!?;]\s*"
STOP_TITLE=r"(?:부터|까지|별로|별|외의|없는|다른|통합|지난|[을를이가]한|만|적인|위한|늦게|먼저|주요|제외한|늦은|으로|여부|경우|정렬|반대|보다|기준|필수|임의|기타|같은|먼|빠른|이후|이전|동일|아닌|새로운|수정|보내|된|했던|인의)(?=\s)"
# Alternative inventories with an explicitly stated size must agree with it.
COUNTED=(r"^("+ATOM+r"(?:\s*[,·]\s*"+ATOM+r"){1,7})\s+(두|세|네|다섯|여섯|일곱|여덟|[2-8])\s*"
         r"(?:단계|과정|가지|개|명|사람|팀|항목|공정)(?:이야|입니다|야|다|예요|이\s*참가했어|이\s*있어|이\s*참여해)?[.!?;]\s*")
NUM={"두":2,"세":3,"네":4,"다섯":5,"여섯":6,"일곱":7,"여덟":8}
LINKED=r"^"+SUB+r"\s+(?:첫째|첫\s*번째|먼저|맨\s*앞|처음)(?:이?고|이며|이고요)\s+"+SUB+r"\s+그\s*(?:바로\s*)?다음"+VERB+r"$"


def declared_rules():
    # Only with an explicit roster. These endings could be part of an
    # unconstrained name and are too ambiguous to discover new entities.
    return [
        ("before",False,r"^"+SUB+r"\s+없이는\s+"+OBJ+r"\s+못\s+해$"),
        ("before",False,r"^"+SUB+r"\s*해야(?:만)?\s+"+OBJ+r"\s*할\s*수\s*있(?:어|다|어요|습니다)$"),
        ("before",True,r"^"+SUB+r"\s+"+SUB+r"\s*(?:끝나고|끝난\s*(?:뒤|후)|마치고)\s*(?:켜|꺼|진행해|열어|닫아|해)$"),
        ("before",True,r"^"+SUB+r"\s+"+OBJ+r"\s+(?:켜고|끄고|닫고|열고|마치고|끝내고|하고)\s*나서(?:야|해|한다|요)$"),
    ]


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
        ("adjacent",False,ITEM+r"(?:와|과|하고|랑|이랑)\s+"+SUB+r"\s*(?:서로\s*)?(?:붙여|붙어야\s*해|붙여\s*줘|연속으로\s*해|나란히\s*둬|연달아\s*와야\s*해|인접해야\s*해)"),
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
    return dict(atom=ATOM,label=LABEL,bare=BARE,title_guard=STOP_TITLE,item=ITEM,start=STARTS,strip=STRIP,want=WANT,hint=HINT,bad=BAD,
                tail=ROSTER_END,reserved=RESERVED,rules=rules(),declared_rules=declared_rules(),
                counted=COUNTED,numerals=NUM,linked=LINKED)


def is_sequence(text):
    return isinstance(text,str) and bool(re.search(r"순서|차례|순번",text))


def read(text):
    need(isinstance(text,str) and len(text)<=2400,"input")
    text=question(re.sub(r"\s*[\r\n]+\s*",". ",text.strip()))
    need(not re.search(BAD,text),"scope")
    body=re.sub(LABEL,"",text,count=1)
    roster=[]
    counted=re.match(COUNTED,body)
    bare=re.match(BARE,body)
    start=counted or re.match(STARTS,body) or bare
    if start and re.search(r"[,·]",start[1]):
        items=start[1] if counted or start is bare else re.sub(ROSTER_END,"",start[1]).strip()
        roster=[v.strip() for v in re.split("[,·]",items)]
        if counted:
            need(len(roster)==NUM.get(counted[2],int(counted[2]) if counted[2].isdigit() else 0),"names")
        need(2<=len(roster)<=8 and len(set(roster))==len(roster),"names")
        need(all(re.fullmatch(ATOM,v) and v not in RESERVED for v in roster),"names")
        body=body[start.end():]
    patterns=rules()
    if roster:
        # With an explicit inventory, "종이" belongs to the name rather than "종" + 이.
        group="("+"|".join(sorted(roster,key=lambda x:-len(x)))+")"
        patterns=[(op,rev,p.replace(ITEM,group)) for op,rev,p in patterns+declared_rules()]
        linked=LINKED.replace(ITEM,group)
    facts=[]
    names=[]
    queries=0
    for part in re.split("[.!?;,\n]+",body):
        part=re.sub(STRIP,"",part.strip(),count=1).strip()
        if not part:
            continue
        if re.fullmatch(WANT,part):
            need(not re.search(STOP_TITLE,part.split("순서")[0].split("순번")[0].split("차례")[0]),"scope")
            queries+=1
            continue
        link=re.fullmatch(linked,part) if roster else None
        if link:
            need(link[1]!=link[2],"names")
            facts.extend([dict(op="first",names=[link[1]],source=part),
                          dict(op="next",names=[link[1],link[2]],source=part)])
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
