"""Conservative, local extraction for fixed and interchangeable kit components.

The complete input must be consumed. Unknown modifiers, quantities and trailing
instructions cause HOLD rather than partially interpreting the question.
"""
import re
import unicodedata
from .zero_engine import Hold, Plan, MAX_UNITS, need, natural


WORDS = dict(zip("one two three four five six seven eight nine ten".split(),range(1,11)))
WORDS.update({"a":1,"an":1,"한":1,"하나":1,"두":2,"둘":2,"세":3,"셋":3,"네":4,"넷":4,
              "다섯":5,"여섯":6,"일곱":7,"여덟":8,"아홉":9,"열":10})
NUMBER = r"(?:[0-9]{1,13}|"+"|".join(sorted(WORDS,key=len,reverse=True))+r")"
UNIT = r"(?:개|장|매|병|알|봉|통|대|자루|권|판|송이|팩|쌍|명|칸|블록|조각|마리|줄|벌|대분)"
LABEL = r"[가-힣a-z][가-힣a-z0-9_]*(?: [가-힣a-z][가-힣a-z0-9_]*){0,3}"
OUTPUT_KO = r"(?:세트|상자|묶음|박스|키트|패키지|선물|꾸러미|봉지|제품|개|팩|인분|조|팀|모둠|가방|접시|세트상품|다발|팔찌|목걸이)"
OUTPUT_EN = r"(?:sets?|kits?|packs?|bundles?|box(?:es)?|teams?|units?|orders?|bags?|gifts?|packages?|baskets?|trays?|necklaces?|batches|batch|meals?|pairs?|bouquets?|boards?|boxes of goods)"
PREFIX_KO = (rf"(?:한\s*{OUTPUT_KO}\s*(?:에는|에|마다|당|를 만들 때|을 만들 때|를 만들려면|을 만들려면)|"
             rf"{OUTPUT_KO}\s*(?:하나에|한 개에|1개에|한 개당|1개당|마다|당|에는|에)|1\s*{OUTPUT_KO}\s*(?:당|에))")
PREFIX_EN = (rf"(?:(?:each|every|one|a|per)\s+(?:complete |finished |gift |full )?{OUTPUT_EN}"
             r"(?:\s+(?:requires|takes|needs|uses|contains|costs|consumes|must include|must contain|is made with|is made from))?"
             rf"|(?:to make|for) (?:one |a |each ){OUTPUT_EN}(?: we need| you need| use)?)")
PREFIX = re.compile(rf"(?:{PREFIX_KO}|{PREFIX_EN}\b)\s*[:=]?\s*")
KQ = (rf"(?:최대(?:로)?\s*)?(?:(?:몇|얼마나|가능한)\s*{OUTPUT_KO}?|{OUTPUT_KO}\s*(?:몇 개|수))"
      r"\s*(?:나|까지|를|을|가|이|이나|씩)?\s*(?:(?:만들|제작할|구성할|조립할|포장할)\s*"
      r"(?:수\s*(?:있(?:어|을까|나|나요|을까요|습니까|지|니|냐|을지|는지)?|있을까)|어|어져|까|지|나|수있나)|"
      r"가능(?:해|할까|한가|할까요|한가요|합니까|하니)?|이야|야|인가요|인가|이니|이지|돼|돼요|나와|나오니|나올까|일까)?"
      r"(?:\s*(?:알려줘|계산해줘|구해줘))?")
EQ = (rf"(?:(?:how many|what is the maximum number of|find the maximum number of|return the maximum number of|"
      rf"maximize the number of)\s+(?:(?:complete|full|finished|gift) )*{OUTPUT_EN}"
      r"(?:\s+(?:can (?:we|i|you) (?:make|build|produce|assemble|form|pack|create)|"
      r"can be (?:made|built|produced|assembled|formed|packed|created)|are possible|is possible))?)")
QUESTION = re.compile(rf"(?:{KQ}|{EQ})[.?! ]*$")
JOIN = r"\s*(?:[,;]\s*(?:and\s+|그리고\s*)?|\s+(?:and|plus|그리고|및)\s+|\s*\+\s*|(?<=개)[와과랑]|(?<=장)[과와]|(?<=병)[과와]|(?<=알)[과와]|(?<=봉)[과와]|(?<=권)[과와]|(?<=팩)[과와]|(?<=명)[과와]|(?<=대)[과와]|(?<=송이)[과와]|(?<=자루)[과와]|(?<=조각)[과와]|(?<=통)[과와]|(?<=마리)[과와]|(?<=벌)[과와]|(?<=쌍)[과와]|(?<=하나)[와과]|(?<=둘)[와과]|(?<=셋)[와과])\s*"


# Shared patterns exported as data for the offline browser build.
GRAMMAR={
    "prefix":PREFIX.pattern, "question":QUESTION.pattern, "join":JOIN,
    "words":WORDS, "number":NUMBER, "unit":UNIT, "label":LABEL,
    "stockStart": r"^(?:(?:재고|보유량|보유|재료|수량|stock|inventory|available)\s*[:=]\s*|"
                   r"(?:(?:i|we|you) have|given|there are|with)\s+|(?:지금|현재|지금은|나는|우리는)\s+)",
    "stockEnd": r"(?:(?:가|이|를|을)?\s*(?:(?:가지고|갖고)\s*)?"
                   r"(?:있어|있고|있어요|있다|있습니다|있을 때|있는데|있다면|보유 중|남았어|있음|있다고 해)|"
                   r"\s*(?:으로|로)|\s+(?:on hand|in stock|available))$",
    "bodyEnd": r"\s*(?:(?:를|을|가|이|씩)?\s*(?:(?:더|추가로)\s*)?"
                  r"(?:필요(?:하다|해요|해|하고|함|해도|합니다|하면|할 때|하다면|한데|해서)|"
                  r"들어(?:가|가요|간다|가면|갑니다)|넣(?:어|어야 해|으면|는다|습니다)|"
                  r"사용(?:해|한다|하면|할 때)|쓰(?:면|고|는데)|쓴다|써|쓸 때|추가(?:해|하면|한다)|"
                  r"들어가는 경우|소모(?:해|한다)|들어감))$",
    "badLabel": r"\b(?:or|and|except|only|not|about|minus|at least|reserve|reserved|broken|damaged|spoiled|unusable|unavailable|defective|remaining|missing|excluding|without|unless|with)\b|"
                           r"이상|이하|미만|제외|남기|최대|최소|(?:^| )약(?: |$)|빼고|대략|또는|남겨|미입고|예약|불량|반품|폐기|고장|파손|판매금지|어림|정도|빼면|품절",
    "pair": rf"(.+?)(?:과|와)\s+(.+?)(?:을|를)?\s+({NUMBER})\s*({UNIT})씩",
    "eachKo": rf"(?:각각?|각 색깔|각 색상|각 색|각 재료(?:를)?|종류별로|색깔별로|색상별로)\s*({NUMBER})\s*({UNIT})?(?:씩)?",
    "eachEn": rf"({NUMBER})\s+(?:(?:bead|unit|piece|tile|item)s?\s+)?(?:of |from )?each(?: (?:material|type|kind|color|colour|resource))?()",
    "anyKo": rf"(?:(?:그중|둘 중|둘 중에서|셋 중|세 가지 중|남은 재료 중|나머지 중|어느 색이든|색상 무관|색깔 무관|"
                         rf"아무 색(?:이나)?|아무 재료(?:나)?|아무거나|어떤 것이든)\s*)+(?:아무거나\s*)?(?:추가로\s*)?({NUMBER})\s*({UNIT})?(?:씩)?(?:\s*추가)?",
    "anyEn": rf"({NUMBER}|a third)\s+(?:(?:additional|extra|more)\s+)?(?:(?:bead|unit|piece|tile|item)s?\s+)?(?:of |from )?(either|any)(?: (?:type|color|colour|kind|material|resource))?",
    "leading": rf"({NUMBER})\s+(?:units?\s+)?(?:from |of )?(?:either )?(.+)",
    "trailing": rf"(.+?)\s*(?:[=:]\s*)?({NUMBER})\s*({UNIT})?(?:씩)?",
    "group": r"\s*(?:/|\s+or\s+|\s+또는\s+|이나\s+|혹은\s+)\s*",
    "alternatives": r"\s*(?:\||\s+or alternatively\s+|\s+또는 다른 방식으로\s+|;?\s*대안\s*:\s*)\s*",
}


def clean(question):
    need(type(question) is str and 1 <= len(question) <= 1600, "length")
    text = unicodedata.normalize("NFKC",question).lower().strip()
    need(not re.search(r"[^가-힣a-z0-9_.,:;/?!=+|\s()·]",text), "characters")
    # Commas are item separators except inside properly grouped integers.
    text = re.sub(r"(?<![0-9,])[0-9]{1,3}(?:,[0-9]{3})+(?![0-9,])",
                  lambda m:m[0].replace(",",""),text)
    text = re.sub(r"[\r\n]+","; ",text)
    text = re.sub(r"\s+"," ",text)
    need(not re.search(r"\d\.\d|\d\s*~|[0-9]{14}|!.*[가-힣a-z0-9]",text), "quantity")
    return text.strip(" .;?!")


def number(raw):
    n = int(raw) if raw.isascii() and raw.isdigit() else WORDS[raw]
    need(natural(n, MAX_UNITS), "quantity")
    return n


def separate(text):
    # An interposed "how many ... if each ..." is the complete question.
    candidates = list(PREFIX.finditer(text))
    need(candidates, "missing_per_unit")
    first = candidates[0]
    stock = text[:first.start()].strip(" .;,:")
    need(stock, "missing_stock")
    body = text[first.end():].strip()
    if re.search(r"\sif$",stock):
        stock = stock[:-3].strip()
    middle = QUESTION.search(stock)
    if middle:
        stock = stock[:middle.start()].strip(" .;,:")
    tail = QUESTION.search(body)
    if tail:
        body = body[:tail.start()].strip(" .;,:")
    else:
        need(middle or re.search(r"(?:재고|stock|보유|inventory)\s*[:=]",stock) or
             re.search(r"(?:세트당|묶음당|한 세트에|per kit|each kit)",first[0]), "missing_question")
    stock = re.sub(GRAMMAR["stockStart"],"",stock)
    stock = re.sub(GRAMMAR["stockEnd"],"",stock).strip(" .;,:")
    body = re.sub(GRAMMAR["bodyEnd"],"",body)
    body = re.sub(r"(?<=개)[를을이가]$","",body).strip(" .;,:")
    need(bool(stock and body), "incomplete_question")
    return stock,body


def split_terms(line):
    terms = re.split(JOIN,line)
    need(1<=len(terms)<=24 and all(terms),"separator")
    return terms


def inventory(text,body=""):
    stock,units = {},{}
    for part in split_terms(text):
        item = re.fullmatch(rf"({LABEL}?)\s*(?:[=:]\s*|\s+)({NUMBER})\s*({UNIT})?",part)
        if not item:
            item = re.fullmatch(rf"([가-힣]+?)\s*([0-9]+)\s*({UNIT})",part)
        if item:
            name,raw,u = item.groups()
            if u and len(name)>1 and name[-1] in "이가은는":
                stem=name[:-1]
                # A particle can also be the last syllable of a noun, such as 종이.
                if name.endswith(("구슬이","재료가","블록이")) or (
                        re.search(r"(?<![가-힣a-z0-9_])"+re.escape(stem)+r"(?=\s|[0-9/+,:]|$)",body)
                        and name not in body):
                    name=stem
        else:
            item = re.fullmatch(rf"({NUMBER})\s+({LABEL})",part)
            need(item,"stock_syntax")
            raw,name = item.groups()
            u = None
        need(1<=len(name)<=48 and name not in stock and
             not re.search(GRAMMAR["badLabel"],name), "stock_label")
        stock[name]=number(raw)
        units[name]=u
    need(len(stock)<=8, "materials")
    return stock,units


def aliases(names):
    result={}
    for i,name in enumerate(names):
        options={name}
        if name.isascii():
            if name.endswith("s") and not name.endswith("ss"):
                options.add(name[:-1])
                if name.endswith(("xes","ches","shes")):
                    options.add(name[:-2])
                if name.endswith("ies"):
                    options.add(name[:-3]+"y")
            if " " in name:
                options.add(name.split()[0])
        elif " " in name and name.split()[-1] in ("구슬","블록","공","종이","카드","천"):
            options.add(name.split()[0])
        for option in options:
            result[option]=result.get(option,0) | (1<<i)
    for i,name in enumerate(names):
        result[name]=1<<i
    return result


def requirements(body,stock,units):
    names=tuple(stock)
    full=(1<<len(names))-1
    table=aliases(names)

    def resolve(label,u=None):
        mask=table.get(label,0)
        need(mask and mask.bit_count()==1,"unknown_material")
        actual=units[names[mask.bit_length()-1]]
        need(not u or not actual or u==actual, "unit_mismatch")
        return mask

    def same_units(mask):
        choices={units[name] for i,name in enumerate(names) if mask & (1<<i)}
        need(len(choices)<=1,"unit_required")

    def each_or_any(p):
        m=re.fullmatch(GRAMMAR["pair"],p)
        if m:
            left=resolve(m[1],m[4])
            second=m[2] if m[2] in table else re.sub(r"(?:을|를)$","",m[2])
            right=resolve(second,m[4])
            need(left!=right,"repeated_requirement")
            return [(left,number(m[3])),(right,number(m[3]))]
        m = re.fullmatch(GRAMMAR["eachKo"],p)
        if not m:
            m = re.fullmatch(GRAMMAR["eachEn"],p)
        if m:
            return [(resolve(name,m[2]),number(m[1])) for name in names]
        m = re.fullmatch(GRAMMAR["anyKo"],p)
        if m:
            need("둘 중" not in p or len(names)==2,"ambiguous_choice")
            need(not ("셋 중" in p or "세 가지" in p) or len(names)==3,"ambiguous_choice")
            same_units(full)
            for n in names:
                resolve(n,m[2])
            return [(full,number(m[1]))]
        m = re.fullmatch(GRAMMAR["anyEn"],p)
        if m:
            same_units(full)
            need(m[2]!="either" or len(names)==2,"ambiguous_choice")
            return [(full,1 if m[1]=="a third" else number(m[1]))]
        return None

    def fixed_or_group(p):
        p=re.sub(r"^(?:추가로 |추가 |더 |또 |plus )","",p)
        p=re.sub(r"(?<=개)(?:를|을)?\s*더$","",p)
        special=each_or_any(p)
        if special:
            return special
        m = re.fullmatch(GRAMMAR["leading"],p)
        if m and not re.search("[가-힣]",p):
            qty,label,u=number(m[1]),m[2],None
        else:
            m = re.fullmatch(GRAMMAR["trailing"],p)
            need(m, "requirement_syntax")
            label,qty,u=m[1].strip(),number(m[2]),m[3]
        if label.endswith(" 중"):
            label=label[:-2].strip()
        parts = re.split(GRAMMAR["group"],label.strip("()"))
        mask=0
        for name in parts:
            bit=resolve(name.strip(),u)
            need(not bit & mask,"repeated_choice")
            mask|=bit
        need(len(parts)==1 or qty==1 or "/" in label or "from " in p or " 중" in p, "ambiguous_choice")
        same_units(mask)
        return [(mask,qty)]

    def slots(text):
        terms=split_terms(text)
        total={}
        for term in terms:
            if term.startswith("a third "):
                need(sum(total.values())==2,"ordinal_mismatch")
            for mask,qty in fixed_or_group(term):
                need(mask not in total, "repeated_requirement")
                total[mask]=qty
        return tuple(sorted(total.items()))

    body=re.sub(r"(?<=씩)\s*쓰고\s+",", ",body)
    options = re.split(GRAMMAR["alternatives"],body)
    for option in options:
        depth=0
        for c in option:
            depth+=int(c=="(")-int(c==")")
            need(0<=depth<=1,"parentheses")
        need(depth==0,"parentheses")
    if len(options)==1:
        return Plan(names,slots(body))
    need(len(options)==2,"two_alternatives_only")
    vectors=[]
    for option in options:
        row=[0]*len(names)
        for mask,qty in slots(option.strip("() ")):
            need(mask.bit_count()==1,"mixed_alternatives")
            row[mask.bit_length()-1]=qty
        vectors.append(tuple(row))
    return Plan(names,recipes=tuple(vectors))


def extract_details(question):
    stock_text,body=separate(clean(question))
    stock,units=inventory(stock_text,body)
    plan=requirements(body,stock,units)
    return plan,stock,units


def extract(question):
    plan,stock,_=extract_details(question)
    return plan,stock
