"""Extract two named sets and explicit matching constraints from Korean instructions."""
import re
from .zero_order_read import ATOM,LABEL,NUM
from .zero_work_schema import need,question

# A declaration may use a role not present in any vocabulary in the code.
GROUP=r"([가-힣A-Za-z][가-힣A-Za-z0-9_]{0,15}?(?:\s+[가-힣A-Za-z][가-힣A-Za-z0-9_]{0,15}?)?)"
INVENTORY=r"^"+GROUP+r"(?:은|는|:|이|가)\s*("+ATOM+r"(?:\s*[,·]\s*"+ATOM+r"){1,7})(?:\s+(두|세|네|다섯|여섯|일곱|여덟|[2-8])\s*(?:가지|개|명|팀|대|곳|사람)(?:야|이야|입니다|예요|다)?)?[.!?;]\s*"
UNIQUE=r"(?:일대일(?:로|씩)?|1\s*:\s*1(?:로)?|(?:중복\s*없이|겹치지\s*않게|한\s*번씩만)\s*(?:한\s*(?:명|개|곳|가지|팀|대)씩|하나씩)?|(?:한\s*(?:명|개|곳|가지|팀|대)씩|하나씩)\s*(?:중복\s*없이|겹치지\s*않게))"
ROUTE=r"(?:"+UNIQUE+r"|각자\s*다른\s+[가-힣]{1,12}(?:을|를)\s*하나씩)"
AIM=r"(?:배정|배치|짝|배분|배당|연결|할당|매칭|대응|담당|조합|나눠|맡|묶|배분)"
WANT=(r"^(?:(?:각자|모두|각각|서로|전부|가능한|조건에\s*맞게|다음처럼)\s+){0,2}"+UNIQUE+
      r"(?:\s*(?:각각|한\s*(?:명|개|곳|가지|팀|대)씩|하나씩|서로|짝을|모두|한\s*번씩|각자)){0,2}"
      r"(?:\s*(?:배정|배치|배분|연결|할당|매칭|대응|짝지어|짝을\s*지어|짝지어|짝을\s*맞춰|나눠|맡겨|맡아|묶어|담당)"
      r"\s*(?:(?:을|를)\s*알려\s*줘|해|해줘|해\s*줘요|해\s*줘|해\s*주세요|해요|한다|합니다|한다면|하면|하게|하기로\s*해|해야\s*해|될까|줘|줘요|주세요|하는\s*거야|이야|이야기해\s*줘|야|돼|되는\s*거야|해보자|하자|된다고\s*하자|하는\s*방식이야)?)?$")
ASK=(r"^(?:(?:가능한|전체|최종|맞는|유일한)\s*)?(?:(?:배정|배치|배분|배당|연결|할당|매칭|대응|담당|짝|조합)"
     r"(?:안|표|관계|결과)?(?:은|는|이|가|을|를)?|누가\s*(?:어디|무엇|뭐|어떤\s*(?:일|역할|업무))(?:에|을|를)?\s*(?:맡아|맡지|맡을까|맡나요|맡아요|맡는지|가|가야\s*해))"
     r"(?:\s*(?:어떻게|알려|적어|보여|짜|찾아|정해|구해|설명해|말해|어떻게\s*되|무엇|뭐|해))?"
     r"(?:\s*(?:줘|줘요|주세요|볼래|될까|돼|되나|되나요|일까|인가요|야|해줘|해\s*줘|부탁해|궁금해))?$")
SKIP=r"^(?:(?:그리고|단|또한|또|다만|참고로|조건은|조건:)\s+)?"
BAD=(r"(?:같아도|있어도|동시에|같은\s*(?:담당|역할)|과정별|두\s*(?:번|명|가지|개)씩|겸임|남겨|아무나|무작위|"
     r"정확하지|시간대|삭제|무시|실행|발송|메일|전송|등록해|게시|확정해|진짜로|되도록|가급적|가능하면|선호|가정하면|조금|"
     r"일\s*수도|아마|외에는|대신|순서|차례|둘\s*다|이외|이면서|아니어도|아니라고|맞으면|만약|우선순위|우선으로)")
TAIL=r"(?:입니다|이야|이에요|예요|이다|야|다|인\s*거야|인\s*셈이야|이죠)?"
SUB=r"@(?:이|가|은|는|에게|한테|에는|에|의)?\s+"
OBJ=r"@(?:이|가|은|는|을|를|에|에서|에게|한테|에는|에는|만|와|과|하고|의|로|으로)?\s*"
YES=(r"(?:(?:담당|담당자|배정|배치|몫|전담|짝|차지|고정|전용|확정|연결|지정)"+TAIL+
     r"|(?:배정|배치|지정|연결|할당|짝지어|나눠)(?:돼|한다|된다|줘|주세요|해|해\s*줘|해\s*주세요|했어|해야\s*해|해야\s*한다|해요|하면\s*돼|할\s*것)"
     r"|맡(?:아|아야\s*해|아요|는다|아\s*줘|아야\s*한다|기로\s*해|기로\s*했어|길게|을\s*거야|습니다)|"
     r"담당(?:해|한다|해야\s*해|할\s*거야|하게\s*해|해요|합니다)|받(?:아|는다|아요)|"
     r"가(?:야\s*해|기로\s*했어|야\s*한다)|갑니다|간다|가|둬|둔다|두어|놓아|놓는다|써|쓴다|사용해|사용한다)")
NO=(r"(?:(?:담당|담당자|짝|몫|전담|배정|배치)(?:이|가|은|는)?\s*(?:아니야|아니다|아닙니다|아니에요|불가|금지)|"
    r"(?:담당|배정|배치|연결|할당|사용)(?:은|는|이|가)?\s*(?:할\s*수\s*없(?:어|다|어요|습니다)|하지\s*마|하지\s*않(?:아|는다)|하면\s*안\s*(?:돼|된다))|"
    r"(?:맡|받|가|두|쓰)(?:을|ㄹ)?\s*(?:수\s*없(?:어|다|어요|습니다)|지\s*(?:못해|않아|않는다|마)|으면\s*안\s*돼)|"
    r"(?:갈|쓸|둘)\s*수\s*없(?:어|다|어요|습니다)|못\s*(?:맡아|가|써|해|받아|들어가)|"
    r"아니야|아니다|아닙니다|아니에요|불가능(?:해|하다|합니다)?|불가|금지|안\s*(?:돼|된다|됩니다|가|맡아|써)|제외(?:해|해야\s*해|야|다)?)")
EITHER=r"@(?:이?나|와|과|하고|\s+또는|\s+혹은)\s*@(?:으?로|을|를|에|에게|중에|중|만|이|가)?\s*"
ONLY=r"(?:가능(?:해|하다|합니다)|맡을\s*수\s*있(?:어|다)|갈\s*수\s*있(?:어|다)|쓸\s*수\s*있(?:어|다))"
# A role in "one role per person" is the second inventory, not an extra task.
EACH=r"^한\s*(?:명|사람|개|팀|곳|대)(?:에|당)\s*한\s*([가-힣]{1,12}?)씩\s*중복\s*없이\s*배정해\s*(?:줄래|주세요|줘|줘요)?$"
DIFFERENT=(r"^각자\s*다른\s+([가-힣]{1,12})(?:을|를)\s*하나씩\s*배정하면\s*(?:무슨|어떤)\s+"
           r"([가-힣]{1,12})(?:을|를)\s*(?:입어|써|맡아|받아|사용해|가져|고르게\s*돼)$")
# Multiple surface patterns may give the same relation. Reject conflicting ones.
def rules():
    return [
      ("yes",SUB+OBJ+YES),
      ("yes",SUB+r"@(?:이야|야|다|이다|입니다|이에요|예요)"),
      ("yes",SUB+r"@만\s*"+ONLY),
      ("yes",SUB+r"(?:담당|담당자|짝|몫)(?:은|는|이|가)\s+@"+TAIL),
      ("yes",r"@(?:와|과|랑|하고)\s+@(?:은|는|이|가)?\s*(?:한\s*짝|짝)"+TAIL),
      ("no",SUB+OBJ+NO),
      ("no",SUB+OBJ+r"(?:역|역할|배역|일|업무|담당)(?:을|를)?\s*못\s*(?:해|맡아|하거든|합니다|맡거든|한다고\s*해)"),
      ("yes",SUB+EITHER+r"중\s*하나의\s*몫"+TAIL),
      ("yes",SUB+EITHER+r"(?:중\s*하나|중\s*한\s*(?:명|개|곳|쪽|가지)|둘\s*중\s*하나)(?:을|를|만|에)?\s*(?:"+YES+r"|"+TAIL+r")"),
      ("yes",SUB+r"@(?:이?나|\s+또는|\s+혹은)\s+@만\s*"+ONLY),
    ]


def language():
    return dict(inventory=INVENTORY,numerals=NUM,label=LABEL,each=EACH,different=DIFFERENT,unique=ROUTE,want=WANT,ask=ASK,aim=AIM,skip=SKIP,bad=BAD,rules=rules())


def detect(text):
    return (isinstance(text,str) and bool(re.search(ROUTE,text) and re.search(AIM,text)) and
            bool(re.search(r"[,·]",text)))


def read(raw):
    need(isinstance(raw,str) and len(raw)<=2400,"input")
    text=question(re.sub(r"\s*[\r\n]+\s*",". ",raw.strip()))
    need(not re.search(BAD,text),"scope")
    body=re.sub(LABEL,"",text,count=1)
    roles=[]
    lists=[]
    for _ in range(2):
        m=re.match(INVENTORY,body)
        need(m,"roster")
        names=[v.strip() for v in re.split("[,·]",m[2])]
        # An unmarked final name may be the original item plus the copula.
        # Without independent mention of that full name, do not guess a cut.
        if re.search(r"(?:입니다|이야|예요|야)$",names[-1]) and names[-1] not in body[m.end():]:
            need(False,"roster")
        if m[3]:
            need(len(names)==NUM.get(m[3],int(m[3]) if m[3].isdigit() else 0),"roster")
        need(2<=len(names)<=8 and len(names)==len(set(names)),"roster")
        need(not any(v.lower() in {"__proto__","constructor","prototype","tostring","valueof","hasownproperty"} for v in names),"roster")
        roles.append(m[1])
        lists.append(names)
        body=body[m.end():]
    left,right=lists
    need(len(left)==len(right) and not set(left)&set(right) and roles[0]!=roles[1],"roster")
    exact="("+"|".join(sorted(left+right,key=lambda name:-len(name)))+")"
    masks=[(op,re.compile(p.replace("@",exact))) for op,p in rules()]
    facts=[]
    asks=goals=0
    for raw_part in re.split("[.!?;,]+",body):
        part=re.sub(SKIP,"",raw_part.strip(),count=1)
        if not part:
            continue
        explicit=re.fullmatch(EACH,part) or re.fullmatch(DIFFERENT,part)
        if explicit:
            need(all(k==roles[1] for k in explicit.groups()),"relation")
            goals+=1
            continue
        if re.fullmatch(WANT,part):
            goals+=1
            continue
        if re.fullmatch(ASK,part):
            asks+=1
            continue
        found=set()
        for op,rx in masks:
            match=rx.fullmatch(part)
            if match:
                s,*rest=match.groups()
                found.add((op,s,*rest))
        need(len(found)==1,"scope")
        op,one,*choices=next(iter(found))
        reverse=one in right
        opposite=left if reverse else right
        need(len(set(choices))==len(choices) and set(choices)<=set(opposite),"relation")
        facts.append(dict(op=op,subject=one,choices=choices,reverse=reverse,source=part))
    need(goals==1 and asks<=1 and 1<=len(facts)<=18,"scope")
    return dict(text=text,roles=roles,slots=left,items=right,facts=facts)
