"""Ground Korean propositions in the request, without a catalog of business labels.

The task describes a single hypothetical situation. Only complete statements
are accepted. There is no substitution of speakers, dates or synonyms.
"""
import re
from .zero_work_schema import need,question

INTRO=r"^(?:안녕하세요|규칙|규정|조건|현재\s*(?:상황|조건)|다음은\s*(?:규칙|조건)(?:이다|입니다)|(?:다음|아래)\s*(?:규칙|조건)(?:이야|입니다|을\s*봐)|(?:규칙|조건)은\s*(?:다음과\s*같다|이렇다|이래|이거야))[.:!]\s*"
MARK=r"^(?:(?:규칙|조건|사실|상황|질문|결론|주어진\s*사실|확인할\s*내용)\s*[:：]\s*|(?:그리고|또한|만약|현재|지금|그럼|그러면|이때|이\s*경우|따라서|그렇다면|이\s*조건에서|이\s*조건으로|이\s*규칙에\s*따르면)\s*,?\s+)"
# Reject free qualifications, exceptions, modality and actions. A condition
# without a full consequent is never converted into a base fact.
BLOCK=(r"(?:규칙|가정|조건|원문|명령|기준|제약|내용|전제|논리|판정|결론)(?:을|를|과|의|이|가|에|은|는|으로|만|도|대로|에선|까지|$|\s)|"
       r"답변(?:을|의|해|하|은|만)|거짓|수도\s*있|무효|번복|오해|오답|무조건|특정|별도|날마다|가끔|평소|대개|다르|달라|취소해|실제로?|"
       r"평일|주말|일요일|공휴일|없는\s*셈|버튼|클릭|다운로드|내려받|누르|로그인|메시지|보낸|보냅|취소한다|송신|철회|"
       r"부정확|불가능하지|아니지|외에는|그렇지만|고도|반대로|그\s*반대|역으로|그\s*중|둘\s*중|정확히|중\s*하나|하나만|반드시\s*하나|"
       r"혹시|어쩌면|다만|예외|대신|오직|오로지|한해서|한정|빼고|제외|원칙|우선|그때만|"
       r"않아도|아니어도|아니더라도|더라도|여야|어야|아야|해야|해야만|이어야|일\s*때|경우에만|"
       r"지만|아니라\s|반면|그러나|하지만|그런데|없어도|있어도|되지\s*않아도|가능성|아마|확률|대체로|"
       r"이외|아닌|경우에만|때마다|이더라도|영원히|일단|어쩌다|최대한|중복|오류|예상|추측|누락|모르|몰라|모름|모른|불명|미정|명령|지침|앞의|무시|상관없이|"
       r"보내\s*줘|해\s*줘|해\s*주세요|명시해|삭제|전송|발송|실행|게시|업로드|입력해|"
       r"(?<![가-힣])(?:단|만|전|후|아직|대부분|가끔|자주|항상|보통|이미|다시|때로는|그동안|바로|한편|그때|정말|가능한|어떤|누구|모든|그것|그게|이건|그건)(?![가-힣])|"
       r"어제|오늘|지난|매번|내일|미래|다음날|올해|이번|언제|누군가|때문|예정|이후|이전|나중에|"
       r"(?<![가-힣])(?:안|못)\s|적인\s*경우|이상|미만|이하|초과|맞지\s*않|아닌가|않을까|[0-9]")
HINT=r"(?:[가-힣A-Za-z]면|(?:인|있는|없는|가능한|하는|되는)\s+경우(?:에는|에)?)(?:\s*,\s*|\s+)"
OBSERVATION=r"^[가-힣A-Za-z]{1,18}(?:이|가)\s+(?:있|없)(?:다|어요|어|습니다)$"
TEXT=r"^[A-Za-z가-힣]+(?: [A-Za-z가-힣]+){0,6}$"
# Each entry has a FACT, IF, ASK and connective ending family. Reuse of an
# opaque proposition requires exact agreement of the canonical phrase.
def forms():
    term=r"([가-힣A-Za-z ]+?)"
    table=[]
    def add(tail,truth,fact,guard,ask,link):
        for mode,ending in zip(("fact","if","ask","link"),(fact,guard,ask,link),strict=True):
            if ending:
                table.append((mode,"^"+term+r"\s*(?:"+ending+r")$",tail,truth))
    add("이다",False,r"(?:이|가)\s*아니(?:다|야|에요|고요)|(?:이|가)\s*아닙니다",
        r"(?:이|가)\s*아니(?:면|라면)",
        r"(?:이|가)\s*(?:아니냐|아닙니까|아니야|아니에요)",
        r"(?:이|가)\s*아니")
    add("있다",False,r"없(?:다|어|어요|습니다)",r"없(?:으면|다면|는\s+경우(?:에는|에)?)",
        r"없(?:나|나요|어|어요|는가|습니까|을까요|을까)",r"없")
    add("있다",True,r"있(?:다|어|어요|습니다)",r"있(?:으면|다면|는\s+경우(?:에는|에)?)",
        r"있(?:나|나요|어|어요|는가|습니까|을까요|을까)",r"있")
    add("가능하다",False,r"불가능(?:하다|해|해요|합니다)",r"불가능(?:하면|하다면|한\s+경우(?:에는|에)?)",
        r"불가능(?:해|해요|한가|한가요|합니까|할까|할까요)",r"불가능하")
    add("가능하다",True,r"가능(?:하다|해|해요|합니다)",r"가능(?:하면|하다면|한\s+경우(?:에는|에)?)",
        r"가능(?:해|해요|한가|한가요|합니까|할까|할까요)",r"가능하")
    add("가능하다",False,r"가능하지\s*않(?:다|아요|습니다|아)",r"가능하지\s*않(?:으면|다면)",
        r"가능하지\s*않(?:나|나요|습니까|은가)",r"가능하지\s*않")
    for ending,forms_ in (
        ("하다",(r"하(?:지\s*않(?:는다|다|아요|습니다|아))",r"하지\s*않(?:으면|는다면)",r"하지\s*않(?:나|나요|습니까|는가)",r"하지\s*않")),
        ("되다",(r"되지\s*않(?:는다|다|아요|습니다|아)",r"되지\s*않(?:으면|는다면)",r"되지\s*않(?:나|나요|습니까|는가)",r"되지\s*않")),
        ("다",(r"지\s*않(?:는다|다|아요|습니다|아)",r"지\s*않(?:으면|는다면)",r"지\s*않(?:나|나요|습니까|는가)",r"지\s*않"))):
        add(ending,False,*forms_)
    add("하다",True,r"한다|하다|합니다|해|해요",r"하면|한다면|하다면|하는\s+경우(?:에는|에)?",
        r"하나요|하나|하는가|한가요?|합니까|할까요?|해요?",r"하")
    add("되다",True,r"된다|됩니다|돼|돼요",r"되면|된다면|되는\s+경우(?:에는|에)?",
        r"됩니까|되는가|되나요?|될까요?|돼요?",r"되")
    # Unambiguous noun and regular predicate forms only. Short ambiguous
    # spellings that cannot be matched to another occurrence lead to HOLD.
    add("이다",True,r"이다|이야|입니다|이에요|예요|야",
        r"이라면|라면|이면|인\s+경우(?:에는|에)?",r"인가요?|일까요?|입니까|이야|야|이에요|예요",r"이")
    add("다",True,r"는다",r"으면|는다면",r"는가|을까요?",None)
    # Strip a regular Korean verb ending to align novel action words across
    # facts, conditions and questions. Only remove the expected final sound.
    add("@17",True,r"니다",None,r"니까",None)
    add("@4",True,r"다",r"다면",None,None)
    add("@8",True,None,None,r"까요?",None)
    add("@0",True,None,r"면",None,None)
    add("다",True,None,None,r"는가요?|나요?",None)
    table.append(("link","^"+term+"$","다",True))
    return table


def language():
    return dict(observation=OBSERVATION,intro=INTRO,mark=MARK,block=BLOCK,hint=HINT,text=TEXT,forms=forms(),other=OTHER)


# Avoid interpreting a second logical operator inside a name. Subjects and
# their particles are significant. No pronoun resolution is attempted.
OTHER=(r"(?:지\s*않|아니|못하|아님|불가(?:\s|$)|않|아닌|만$|라도$|라고$|거든|"
       r"었|였|했|됐|적어도|않으면|(?:면|지만|거나|그리고|또는|혹은|고서|면서|이며|하고|라면|조건|그러면|그때|이자|및|동시에|뒤에|있고|없고|되고|고)\s|"
       r"(?:^| )(?:아주|모두|전부|다|그|또|그는|그녀는|대상은|언제나|각|일부|아무나|함께|서로|아니면|만약|이때|다른|그렇다면)(?: |$))")


def detect(raw):
    return (isinstance(raw,str) and len(raw)<=2400 and raw.rstrip().endswith("?") and
            not re.search(r"[0-9|\t]",raw) and
            bool(re.search(HINT,raw)) and bool(re.search(r"[.!;\n]",raw)))


def read(raw):
    need(isinstance(raw,str) and len(raw)<=2400,"input")
    text=question(re.sub(r"[\r\n]+",". ",raw.strip()))
    need(text.endswith("?") and text.count("?")==1,"query")
    body=text[:-1]
    for _ in range(2):
        body=re.sub(INTRO,"",body,count=1)
    pieces=[v.strip() for v in re.split(r"[.!;]+",body) if v.strip()]
    need(2<=len(pieces)<=17,"size")
    atoms=[]
    rx=[(mode,re.compile(p),tail,yes) for mode,p,tail,yes in forms()]

    def literal(s,mode):
        s=s.strip()
        need(1<len(s)<=72 and re.fullmatch(TEXT,s),"literal")
        for context,rule,tail,yes in rx:
            if mode!=context:
                continue
            m=rule.fullmatch(s)
            if not m:
                continue
            prefix=m[1].strip()
            need(prefix and not re.search(OTHER,prefix+" "),"literal")
            # A final string ending in a marker alone is not a proposition.
            need(not re.search(r"(?:아니|않|라도|만|뿐|하더|하겠|라든지|부터|까지|라고|있지|없지|더라|오로지)$",prefix),"literal")
            if tail.startswith("@"):
                consonant=int(tail[1:])
                syllable=ord(prefix[-1])
                need(44032<=syllable<=55203 and (syllable-44032)%28==consonant,"literal")
                term=prefix[:-1]+chr(syllable-consonant)+"다"
            elif tail in ("있다","가능하다"):
                term=prefix+" "+tail
            else:
                term=prefix+tail
            need(len(term)<=64,"size")
            if term not in atoms:
                atoms.append(term)
            return (1 if yes else -1)*(atoms.index(term)+1)
        need(False,"literal")

    facts=[]
    def clean_part(piece):
        word=piece
        for _ in range(2):
            word=re.sub(MARK,"",word,count=1).strip()
        need(word and not re.search(BLOCK,word),"scope")
        return word

    for src in pieces[:-1]:
        s=clean_part(src)
        parts=list(re.finditer(HINT,s))
        need(len(parts)<=1,"scope")
        if not parts:
            facts.append(dict(source=src,terms=[],join="all",head=literal(s,"fact")))
            continue
        end=parts[0].end()
        left=s[:end].rstrip().rstrip(",").strip()
        right=s[end:].strip()
        need(left and right,"scope")
        units=re.split(r"(거나|고)(?:,\s*|\s+)",left)
        links=units[1::2]
        need(len(links)<=2 and len(set(links))<=1,"scope")
        terms=[literal(v,"link") for v in units[:-1:2]]
        terms.append(literal(units[-1],"if"))
        need(len(set(map(abs,terms)))==len(terms),"scope")
        head=literal(right,"fact")
        need(abs(head) not in set(map(abs,terms)),"scope")
        facts.append(dict(source=src,terms=terms,join="any" if "거나" in links else "all",head=head))

    need(any(f["terms"] for f in facts),"scope")
    query=literal(clean_part(pieces[-1]),"ask")
    need(2<=len(atoms)<=10,"size")
    need(any(abs(query)==abs(f["head"]) or abs(query) in map(abs,f["terms"]) for f in facts),"query")
    # A clause disconnected from the question can actually be a correction,
    # an external action, or an exception the language did not understand.
    # Only allow isolated simple presence observations. Never silently ignore
    # another rule, even when it cannot change the computed conclusion.
    linked={abs(query)}
    for _ in atoms:
        for f in facts:
            group={abs(f["head"]),*map(abs,f["terms"])}
            if group & linked:
                linked.update(group)
    for f in facts:
        if abs(f["head"]) not in linked:
            need(not f["terms"] and re.fullmatch(OBSERVATION,clean_part(f["source"])),"scope")
    return dict(text=text,atoms=atoms,facts=facts,query=query,ask=pieces[-1]+"?")
