"""Finite count problems beyond inventory. All patterns must consume the full question."""
from dataclasses import dataclass
from itertools import product
from math import gcd, lcm
import re

from .zero_engine import MAX_UNITS, natural, need
from .zero_lang import clean
from . import zero_process as process

D=r"([0-9]{1,13})"
PACK_KO=rf"(?:물건|상품|제품|쿠키|사과|부품|물품)\s*{D}개를\s*(?:한\s*상자에|상자당|상자 하나에)\s*{D}개씩\s*(?:담으면|넣으면|포장하면)\s*"
PACK_EN=rf"(?:pack|put)\s+{D}\s+(?:items|apples|parts|cookies)\s+(?:in|into)\s+boxes\s+(?:of|holding)\s+{D}(?:\s+each)?[.,; ]+"
EVENT_KO=rf"(?:두 |두 개의 )?(?:신호|알람)(?:가|이)(?: 각각)?\s*{D}초(?:와|,|랑)\s*{D}초마다\s*(?:울려|울려요|울린다|울릴 때)[.,; ]+0초(?:를|는)?\s*(?:제외하고|빼고)\s*{D}초까지\s*"
EVENT_EN=rf"two (?:bells|signals|alarms) (?:ring|sound|flash) every {D} and {D} seconds(?: respectively)?[.,; ]+(?:exclude|excluding) zero[.,; ]+(?:through|up to and including) second {D}[.,; ]+"
ENDING=r"(?:횟수는|횟수|몇 번(?:이야|인가요)?|시간은 몇 번)"
HOW=r"(?:how many times does |count (?:the )?(?:times |seconds )?(?:when )?)"


def spec(title,unit,names,explanation,formula,english,ko,en,example):
    return dict(title=title,unit=unit,names=names.split("/"),explanation=explanation,
                formula=formula,english=english,patterns=[ko,en],example=example)


RULES={
    "boxes":spec("필요한 상자","개","물건 수/상자 용량",
        "마지막 상자가 덜 차도 한 상자로 셉니다. 물건이 없으면 상자가 필요 없습니다.",
        "(a + b - 1) // b","Pack a items into boxes holding b each. How many boxes are needed? Count a partial box.",
        PACK_KO+r"(?:상자가 몇 개 필요(?:해|한가요|할까)|필요한 상자(?:는 몇 개| 수))",
        PACK_EN+r"(?:how many boxes (?:are needed|do we need)|count all required boxes)",
        "상품 23개를 상자당 5개씩 담으면 상자가 몇 개 필요해?"),
    "empty":spec("마지막 상자의 빈칸","칸","물건 수/상자 용량",
        "마지막 상자가 가득 찼거나 물건이 없으면 빈칸은 0입니다.",
        "(-a) % b","Pack a items in order into boxes of capacity b. Count unused places in the last box. No items means zero.",
        PACK_KO+r"마지막 상자(?:에|의)\s*(?:남는 자리|빈칸)(?:는|은|이)?\s*몇\s*(?:개|칸)(?:야|이야|인가요|일까)?",
        PACK_EN+r"(?:how many (?:empty|unused) (?:slots|places) (?:are there |remain )?in the last box|count unused places in the last box)",
        "쿠키 23개를 상자당 5개씩 담으면 마지막 상자에 빈칸은 몇 개야?"),
    "extra":spec("추가로 필요한 상자","개","물건 수/상자 용량/기본 제공",
        "덜 찬 상자도 한 개로 센 뒤 기본 제공 수량을 제외합니다.",
        "max(0, (a + b - 1) // b - c)","Pack a items into boxes of capacity b. You already have c boxes. Count extra boxes to obtain.",
        PACK_KO+rf"(?:기본|무료)\s*{D}개를\s*(?:빼고|제외하고)\s*(?:몇 상자가 더 필요해|추가로 몇 개 필요해)",
        PACK_EN+rf"(?:we have|we already have) {D} boxes[.,; ]+how many (?:more|extra) boxes (?:are needed|do we need)",
        "부품 31개를 상자당 6개씩 넣으면 기본 2개를 빼고 몇 상자가 더 필요해?"),
    "posts":spec("필요한 최소 기둥","개","전체 거리/최대 간격",
        "직선 양 끝에도 기둥을 둡니다. 기둥 수는 구간 수보다 하나 많습니다.",
        "(a + b - 1) // b + 1","An open straight path has length a with a post at each end. Maximum gap b. Count minimum posts.",
        rf"길이\s*{D}m인\s*(?:직선 )?길\s*양 끝에 기둥을 세우고\s*간격은 최대\s*{D}m(?:야|입니다|일 때)[.,; ]+최소 몇 개가 필요(?:해|한가요|할까)",
        rf"(?:a )?straight path (?:of length|measures) {D} ?m (?:needs|requires) posts at both ends[.,; ]+maximum gap {D} ?m[.,; ]+(?:minimum posts|how many posts are needed)",
        "길이 53m인 길 양 끝에 기둥을 세우고 간격은 최대 7m야. 최소 몇 개가 필요해?"),
    "cycles":spec("완료할 수 있는 반복","회","초기 충전량/시작 비용/완료 후 회복",
        "시작할 때 비용 전액이 있어야 합니다. 회복량은 한 번을 마친 뒤에 더합니다.",
        "max(0, (a - c) // (b - c))","Start with a units. Each completed cycle spends b first then restores c. You need b to start. Count complete cycles.",
        rf"(?:충전량|에너지)\s*{D}에서\s*한 번에\s*{D}(?:을|를)\s*쓰고\s*매번\s*{D}(?:을|를)\s*(?:돌려받으면|회복하면)\s*최대 몇 번 (?:가능해|가능한가요|할 수 있어)",
        rf"start with {D} units[.,; ]+each cycle spends {D} (?:then|and then) (?:recovers|restores) {D}[.,; ]+how many complete cycles(?: are possible)?",
        "충전량 20에서 한 번에 6을 쓰고 매번 2를 돌려받으면 최대 몇 번 가능해?"),
}
for key,title,exp,formula,label,ko,en,example in (
    ("both","동시에 울리는 횟수","두 신호가 겹치는 시각만 셉니다.",
     "c // lcm(a, b)","both signals ring together",
     r"(?:둘 다|동시에|두 신호가 동시에)\s*울리는\s*",
     r"(?:both (?:signals|bells|alarms) (?:ring|sound|flash)(?: together)?|both coincide)",
     "두 신호가 4초와 6초마다 울려. 0초를 제외하고 24초까지 둘 다 울리는 횟수는?"),
    ("either","한쪽 이상 울리는 횟수","각 신호 횟수의 합에서 동시에 울리는 횟수를 한 번 뺍니다.",
     "c // a + c // b - c // lcm(a, b)","at least one signal rings, counting an overlap once",
     r"(?:하나 이상|적어도 하나|한쪽 이상)(?:이|가)?\s*울리는\s*",
     r"(?:at least one (?:signal|bell|alarm) (?:rings|sounds|flashes))",
     "두 신호가 4초와 6초마다 울려. 0초를 제외하고 24초까지 하나 이상 울리는 횟수는?"),
    ("exclusive","한쪽만 울리는 횟수","각 신호 횟수의 합에서 동시에 울리는 횟수를 두 번 뺍니다.",
     "c // a + c // b - 2 * (c // lcm(a, b))","exactly one signal rings, excluding overlaps",
     r"(?:한쪽만|하나만)\s*울리는\s*",
     r"(?:exactly one (?:signal|bell|alarm) (?:rings|sounds|flashes))",
     "알람이 5초와 8초마다 울려. 0초는 빼고 40초까지 한쪽만 울리는 횟수는?"),
):
    RULES[key]=spec(title,"회","첫 주기/둘째 주기/마지막 초",exp+" 0초를 빼고 마지막 초를 포함합니다.",
                    formula,"Two signals repeat every a and b seconds from zero. Count seconds when "+label+
                    ", excluding zero through second c inclusive.",EVENT_KO+ko+ENDING,
                    EVENT_EN+HOW+en,example)

EXAMPLES=tuple(rule["example"] for rule in RULES.values())


@dataclass(frozen=True)
class CountPlan:
    kind:str
    steps:tuple = ()

    @property
    def rule(self):
        return (process.RULES if self.kind in process.RULES else RULES)[self.kind]

    @property
    def names(self):
        return tuple(self.rule["names"])

    def describe(self):
        extra = {"stages":[[name,*params] for name,_,params in self.steps]} if self.steps else {}
        return dict(kind="count",operation=self.kind,materials=list(self.names),**extra,
                    title=self.rule["title"],unit=self.rule["unit"],explanation=self.rule["explanation"])

    def stock(self,supply):
        need(type(supply) is dict and set(supply)==set(self.names),"stock_mismatch")
        x=tuple(supply[key] for key in self.names)
        if self.kind in process.RULES:
            need(all(natural(v,MAX_UNITS) for v in x),"process_range")
            process.fields(self.kind,x,self.steps)
            return x
        need(all(natural(v,MAX_UNITS) for v in x) and x[1]>0,"count_range")
        if self.kind in ("posts","both","either","exclusive"):
            need(x[0]>0,"count_range")
        if self.kind=="cycles":
            need(x[2]<x[1],"count_refund")
        return x


def parse_count(question):
    text=question
    if isinstance(text,str):
        text=re.sub(r"\bsingle-elimination\b","single elimination",text,flags=re.I)
    t=clean(text)
    chain=process.flow(t)
    if chain:
        x,steps=chain
        plan=CountPlan("flow",steps)
        stock=dict(zip(plan.names,x,strict=True))
        plan.stock(stock)
        return plan,stock,dict.fromkeys(plan.names)
    for kind,rule in process.RULES.items():
        for i,pattern in enumerate(rule["patterns"]):
            m=re.fullmatch(pattern,t)
            if not m:
                continue
            x=tuple(map(int,m.groups()))
            if not i and "order" in rule:
                x=tuple(x[j] for j in rule["order"])
            plan=CountPlan(kind)
            stock=dict(zip(plan.names,x,strict=True))
            plan.stock(stock)
            return plan,stock,dict.fromkeys(plan.names)
    for kind,rule in RULES.items():
        for pattern in rule["patterns"]:
            m=re.fullmatch(pattern,t)
            if m:
                plan=CountPlan(kind)
                stock=dict(zip(plan.names,map(int,m.groups()),strict=True))
                plan.stock(stock)
                return plan,stock,dict.fromkeys(plan.names)
    return None


def fields(kind,x):
    a,b=x[:2]
    if kind in ("boxes","empty","extra","posts"):
        count=(a+b-1)//b
        if kind=="posts":
            return count+1,{"구간 수":count,"구간 길이 상한 합":count*b}
        k={"boxes":count,"empty":count*b-a,"extra":max(0,count-x[-1])}[kind]
        return k,{"상자 수":count,"전체 자리":count*b,"남는 자리":count*b-a}
    c=x[2]
    if kind=="cycles":
        k=max(0,(a-c)//(b-c))
        return k,{"순소모":b-c,"마지막 시작 직전":a-(k-1)*(b-c) if k else None,
                  "완료 후 잔량":a-k*(b-c)}
    first,second,overlap=c//a,c//b,c//lcm(a,b)
    value={"both":overlap,"either":first+second-overlap,"exclusive":first+second-2*overlap}[kind]
    return value,{"첫 신호":first,"둘째 신호":second,"동시에 울림":overlap}


def verify_count(plan,stock,result):
    """Check exact inequalities for divisions, last possible step, or shared multiples."""
    try:
        x=plan.stock(stock)
        if plan.kind in process.RULES:
            return process.verify(plan.kind,x,plan.steps,result["value"],result["proof"])
        a,b=x[:2]
        k=result["value"]
        p=result["proof"]
        if not natural(k,2*MAX_UNITS) or type(p) is not dict or any(
                v is not None and not natural(v,2*MAX_UNITS) for v in p.values()):
            return False
        op=plan.kind
        if op in ("posts","boxes","empty","extra"):
            count=p["구간 수" if op=="posts" else "상자 수"]
            if count is None or not (count-1)*b<a<=count*b:
                return False
            if op=="posts":
                return k==count+1 and p=={"구간 수":k-1,"구간 길이 상한 합":(k-1)*b}
            if p!={"상자 수":count,"전체 자리":count*b,"남는 자리":count*b-a}:
                return False
            return k=={"boxes":count,"empty":(b-a%b)%b,"extra":max(0,count-x[-1])}[op]
        c=x[2]
        if op=="cycles":
            cost=b-c
            left=a-k*cost
            return (0<=left<b and (not k or left+cost>=b) and
                    p=={"순소모":cost,"마지막 시작 직전":left+cost if k else None,"완료 후 잔량":left})
        first,second,joint=p["첫 신호"],p["둘째 신호"],p["동시에 울림"]
        common=a//gcd(a,b)*b
        if not all(t*v<=c<(t+1)*v for t,v in [(first,a),(second,b),(joint,common)]):
            return False
        only_first,only_second=first-joint,second-joint
        return (len(p)==3 and k=={"both":joint,"either":only_first+only_second+joint,
                                  "exclusive":only_first+only_second}[op])
    except (ValueError,KeyError,TypeError,IndexError):
        return False


def solve_count(plan,stock):
    x=plan.stock(stock)
    if plan.kind in process.RULES:
        k,proof=process.fields(plan.kind,x,plan.steps)
    else:
        k,proof=fields(plan.kind,x)
    out=dict(value=k,proof=proof)
    if not verify_count(plan,stock,out):
        raise ArithmeticError("count certificate mismatch")
    return out


def simulate(kind,x):
    """Small worlds only. Explicitly pack, pay, place or tick without the closed form."""
    a,b=x[:2]
    if kind in ("boxes","empty","extra","posts"):
        count=0
        occupied=0
        for _ in range(a):
            if occupied==0:
                count+=1
            occupied+=1
            if occupied==b:
                occupied=0
        if kind=="posts":
            return count+1
        if kind=="extra":
            return max(count-x[2],0)
        if kind=="empty":
            return b-occupied if occupied else 0
        return count
    c=x[2]
    if kind=="cycles":
        done=0
        while a>=b:
            a=a-b+c
            done+=1
        return done
    count=0
    for t in range(1,c+1):
        hits=int(t%a==0)+int(t%b==0)
        count+=int({"both":hits==2,"either":hits>0,"exclusive":hits==1}[kind])
    return count


def small_counts(plan):
    kind=plan.kind
    if kind in process.RULES:
        return process.small(kind,plan.steps)
    if kind in ("both","either","exclusive"):
        cases=product(range(1,7),range(1,7),(0,1,2,3,5,6,10,12,15,30,31))
    elif kind=="cycles":
        cases=((a,b,c) for b in range(1,7) for c in range(b) for a in range(16))
    elif kind=="extra":
        cases=product(range(13),range(1,7),range(5))
    else:
        cases=product(range(int(kind=="posts"),25),range(1,10))
    return [(x,simulate(kind,x)) for x in cases]
