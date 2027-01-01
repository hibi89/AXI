"""Finite processes for AX ZERO.

Grammar is shared by the browser. The fast result and the independent checker
use different algorithms. Neither path receives candidate expressions.
"""
from itertools import product
from math import comb
import re

from .zero_engine import Hold,need,natural

MAX=10**12
D=r"([0-9]{1,13})"
SEP=r"(?:[.;,]\s*|\s+)"


def rule(title,unit,names,detail,formula,english,patterns,example):
    return dict(process=True,title=title,unit=unit,names=names.split("/"),
                explanation=detail,formula=formula,english=english,patterns=patterns,example=example)


RULES={
    "wait":rule("다음 출발까지","분","도착 시각/운행 간격",
        "0분부터 운행합니다. 출발 시각에 도착하면 바로 탑니다.",
        "(-a) % b","Departures start at 0 every b minutes. Arrival at a may board at a. Return the wait.",
        [rf"(?:셔틀|버스|열차)(?:은|는) 0분부터 {D}분 간격으로 출발한다"+SEP+
         rf"{D}분에 도착했고 그때 출발하는 차도 탈 수 있다"+SEP+r"대기 시간은 몇 분인가",
         rf"(?:도착|도착 시각) {D}분[, ]+간격 {D}분[, ]+0분부터 운행[, ]+정시 탑승 가능[, ]+대기 시간",
         rf"arrival {D} minutes[, ]+departures every {D} minutes from zero[, ]+boarding at arrival allowed[, ]+waiting time"],
        "도착 29분, 간격 7분, 0분부터 운행, 정시 탑승 가능, 대기 시간"),
    "pages":rule("겹치는 화면 수","화면","사진 수/화면 용량",
        "첫 화면은 전체 용량을 쓰고 다음 화면마다 앞의 마지막 한 장을 다시 넣습니다.",
        "min(1, a) + max(0, (a - 2) // (b - 1))",
        "Display a pictures in order, capacity b per screen. Repeat the last picture on each next screen. Minimum screens, zero if a is zero.",
        [rf"(?:사진|이미지|그림) {D}장을 한 화면에 최대 {D}장씩 표시한다"+SEP+
         r"두 번째 화면부터는 직전 마지막 한 장을 맨 앞에 또 표시한다"+SEP+r"최소 몇 화면이 필요한가",
         rf"사진 {D}장[, ]+화면당 {D}장[, ]+한 장씩 겹침[, ]+최소 화면 수",
         rf"show {D} pictures[, ]+{D} per screen[, ]+repeat the last picture on the next screen[, ]+minimum screens"],
        "사진 31장, 화면당 7장, 한 장씩 겹침, 최소 화면 수"),
    "growth":rule("누적 수신자","명","날짜/전달 인원",
        "첫날 한 명이 받고, 각 수신자는 다음 날 한 차례씩 새로운 사람에게 전달합니다.",
        "매일 새 수신자 수에 전달 인원을 곱하고 첫날부터 합산",
        "On day one a single person receives a message. Each recipient reaches b new people exactly the next day, once. Total recipients through day a.",
        [r"첫날 한 명이 소식지를 받는다"+SEP+rf"수신자는 정확히 다음 날 새 사람 {D}명에게 한 번씩 전달하고 그 뒤로 보내지 않는다"+SEP+
         rf"{D}일째까지 받은 사람은 총 몇 명인가",
         rf"{D}일 동안[, ]+첫날 1명[, ]+다음 날 한 번만 {D}명씩 전달[, ]+누적 수신자",
         rf"through day {D} from one recipient on day one[, ]+each reaches {D} new people once on the next day[, ]+total recipients"],
        "5일 동안, 첫날 1명, 다음 날 한 번만 3명씩 전달, 누적 수신자"),
    "shift":rule("근무일 수","일","총 일수/근무/휴무",
        "첫날부터 근무합니다. 완전한 주기와 마지막 주기의 근무일을 따로 셉니다.",
        "a // (b + c) * b + min(b, a % (b + c))",
        "Starting with work, repeat b work days followed by c days off. Return work days during the first a days.",
        [rf"첫날 근무부터 시작해 {D}일 근무하고 {D}일 쉰다"+SEP+rf"이 주기를 반복하면 처음 {D}일 중 근무일은 며칠인가",
         rf"총 {D}일[, ]+{D}일 근무 후 {D}일 휴무 반복[, ]+첫날 근무[, ]+근무일 수",
         rf"first {D} days[, ]+repeat {D} days on and {D} days off[, ]+start on duty[, ]+work days"],
        "총 23일, 4일 근무 후 2일 휴무 반복, 첫날 근무, 근무일 수"),
    "dial":rule("원형 표시 위치","번","이동 칸/전체 칸/시작 위치",
        "위치는 0부터 셉니다. 끝을 지나면 다시 0으로 돌아옵니다.",
        "(a + c) % b","Labels start at zero and end at b minus one. Move a steps forward from c. Return the final label.",
        [rf"on a circular display labelled 0 through {D} exclusive, start at marker {D}"+SEP+
         rf"advance {D} places clockwise toward increasing labels"+SEP+r"which label is reached",
         rf"{D}칸 전진[, ]+전체 {D}칸[, ]+시작 {D}번[, ]+0번부터 순환[, ]+마지막 위치",
         rf"advance {D} steps[, ]+{D} positions from zero[, ]+start at {D}[, ]+final circular position"],
        "26칸 전진, 전체 10칸, 시작 7번, 0번부터 순환, 마지막 위치"),
    "play":rule("단판 대진","라운드","참가자 수",
        "매 라운드 두 명 중 한 명이 진출합니다. 홀수로 남은 한 명은 자동 진출합니다.",
        "남은 인원을 매번 절반으로 올림해 1명까지 반복",
        "Single elimination with a participants. Each round pairs players, winners advance, one bye if odd. Count rounds to one left.",
        [rf"a single elimination tournament starts with {D} players"+SEP+
         r"in each round all remaining players are paired and winners advance"+SEP+
         r"an unpaired player advances automatically"+SEP+r"how many rounds until one remains",
         rf"참가자 {D}명[, ]+단판 토너먼트[, ]+홀수면 한 명 부전승[, ]+우승까지 몇 라운드",
         rf"{D} players[, ]+single elimination[, ]+one bye if odd[, ]+rounds to one winner"],
        "참가자 17명, 단판 토너먼트, 홀수면 한 명 부전승, 우승까지 몇 라운드"),
    "tank":rule("반복 보충 후 잔량","개","시작 수량/일일 차감/일일 보충/일수",
        "매일 있는 만큼만 차감한 뒤 보충합니다. 0일이면 시작 수량이 그대로 남습니다.",
        "max(a + d * (c - b), min(1, d) * c, min(1, d) * c + max(0, d - 1) * (c - b))",
        "Start with a. Repeat d days. Remove up to b available units first then add c units. Return the final level.",
        [rf"a tank holds {D} units at the start"+SEP+rf"each day remove up to {D} units, then add {D} units"+SEP+
         r"there is no upper limit"+SEP+rf"how many units remain after {D} days",
         rf"시작 {D}개[, ]+매일 최대 {D}개 차감 후 {D}개 보충[, ]+{D}일 뒤 잔량",
         rf"start {D} units[, ]+remove up to {D} then add {D} each day[, ]+level after {D} days"],
        "시작 11개, 매일 최대 5개 차감 후 3개 보충, 4일 뒤 잔량"),
    "stairs":rule("계단 오르는 순서","가지","계단 수/큰 걸음",
        "한 칸과 큰 걸음 두 가지로 꼭대기에 정확히 이르는 순서를 셉니다. 0칸은 움직이지 않는 한 가지입니다.",
        "각 높이에 도달하는 수 = 한 칸 전의 수 + 큰 걸음 전의 수",
        "An a-step staircase allows jumps of one or b steps. Count ordered sequences reaching exactly a. The empty sequence counts for zero.",
        [rf"a staircase has {D} steps"+SEP+rf"starting at ground level, each move climbs either one step or exactly {D} steps"+SEP+
         r"how many distinct ordered sequences reach the top exactly",
         rf"계단 {D}칸[, ]+한 번에 1칸 또는 {D}칸[, ]+정확히 오르는 순서 수",
         rf"{D} stairs[, ]+move 1 or {D} steps[, ]+ordered ways to reach the top exactly"],
        "계단 7칸, 한 번에 1칸 또는 3칸, 정확히 오르는 순서 수"),
    "flow":rule("연결 계산","",
        "시작 수량","앞 단계의 결과를 다음 단계의 첫 수량으로 사용합니다. 각 단계의 입력과 출력을 다시 비교합니다.",
        "첫 수량부터 왼쪽에서 오른쪽 순으로 적용",
        "Starting from a, apply each step to the previous result in the given order.",
        [],"흐름: 125 | 화면 8 1 | 포장 4 | 대진 2"),
}
# Reorder the captures into the same input order across equivalent phrasings.
for op,order in {"wait":[1,0],"growth":[1,0],"shift":[2,0,1],"dial":[2,0,1]}.items():
    RULES[op]["order"]=order

# name -> primitive, number of fixed parameters, prompt. Each stage takes
# the preceding integer as an implicit first parameter. No user code executes.
STAGES={
    "포장":("pack",1,"pack into groups of size B, rounding up"),
    "화면":("pages",2,"pages of capacity B with C repeated items after the first"),
    "근무":("shift",2,"count work days in B-on C-off cycles starting on duty"),
    "대기":("wait",1,"time to next departure every B from zero, immediate boarding allowed"),
    "회전":("dial",2,"advance by this many places from C modulo B"),
    "대진":("play",1,"rounds reducing to one by advancing one from each group of up to B"),
    "보충":("tank",3,"for D days first subtract up to B available, then add C"),
}
RULES["flow"]["stages"]=STAGES
RULES["flow"]["unit"]="단위"


def flow(text):
    if not text.startswith("흐름"):
        return None
    parts=[s.strip() for s in text.split("|")]
    m=re.fullmatch(rf"흐름\s*:\s*{D}",parts[0])
    need(m and 2<=len(parts)<=7,"flow")
    steps=[]
    for part in parts[1:]:
        words=part.split()
        need(words and words[0] in STAGES,"flow")
        label=words[0]
        kind,size,_=STAGES[label]
        need(len(words)==size+1 and all(re.fullmatch(D,w) for w in words[1:]),"flow")
        params=tuple(map(int,words[1:]))
        need(all(v<=10**6 for v in params),"process_range")
        steps.append((label,kind,params))
    need(sum(p[2] for _,kind,p in steps if kind=="tank")<=1200,"flow_budget")
    return (int(m[1]),),tuple(steps)


def describe(steps):
    parts=[]
    for label,op,params in steps:
        text=STAGES[label][2]
        for symbol,v in zip("BCD",params):
            text=text.replace(symbol,str(v))
        parts.append(text)
    return ". Then ".join(parts)


def halt_if_bad(op,x):
    need(all(natural(i,MAX) for i in x),"process_range")
    a=x[0]
    if op=="play" and len(x)==1:
        need(a>0,"process_range")
        return
    b=x[1]
    need(b>0,"process_range")
    if op=="pages":
        need((x[2] if len(x)>2 else 1)<b,"overlap")
    if op=="dial":
        need(x[2]<b,"marker")
    if op=="play":
        need(b>=2,"process_range")
    if op=="shift":
        need(b+x[2]<=MAX,"process_range")
    if op=="growth":
        need(a<=36 and b<=1000,"growth")
    if op=="stairs":
        need(a<=55 and 2<=b<=55,"stairs")
    if op=="tank":
        need(x[3]<=10000 and max(x[1:3])<=10**8,"tank")


def scalar(op,x):
    halt_if_bad(op,x)
    a=x[0]
    b=x[1] if len(x)>1 else 2
    c=x[2] if len(x)>2 else 1
    if op=="pack":
        return (a+b-1)//b
    if op=="wait":
        return -a%b
    if op=="pages":
        return 0 if a==0 else max(1,(a-c+b-c-1)//(b-c))
    if op=="growth":
        total=0
        for _ in range(a):
            total=total*b+1
            need(total<=MAX,"growth")
        return total
    if op=="shift":
        q,r=divmod(a,b+c)
        return q*b+min(b,r)
    if op=="dial":
        return (a+c)%b
    if op=="play":
        rounds=0
        while a>1:
            a=(a+b-1)//b
            rounds+=1
        return rounds
    if op=="tank":
        days=x[3]
        delta=c-b
        k=a if not days else max(a+days*delta,c,c+(days-1)*delta)
        need(k<=MAX,"tank")
        return k
    if op=="stairs":
        p=[1]
        for n in range(1,a+1):
            p.append(p[-1]+(p[n-b] if n>=b else 0))
        return p[-1]
    raise Hold("flow")


def check_step(op,x,k):
    """Check the claimed result without calling scalar or using its trace."""
    if not natural(k,MAX):
        return False
    halt_if_bad(op,x)
    a=x[0]
    b=x[1] if len(x)>1 else 2
    c=x[2] if len(x)>2 else 1
    if op=="pack":
        return (k-1)*b<a<=k*b
    if op=="wait":
        return k<b and (a+k)%b==0
    if op=="pages":
        if k==0 or not a:
            return k==a==0
        return (0 if k==1 else b+(k-2)*(b-c))<a<=b+(k-1)*(b-c)
    if op=="growth":
        return k==a if b==1 else k*(b-1)+1==b**a
    if op=="shift":
        rest=(a//(b+c))*c+max(0,a%(b+c)-b)
        return k+rest==a
    if op=="dial":
        return k<b and (k-c)%b==a%b
    if op=="play":
        return k==0 if a<=1 else 1<=k<=40 and b**(k-1)<a<=b**k
    if op=="tank":
        amount=a
        for _ in range(x[3]):
            amount+=c-min(amount,b)
        return k==amount
    if op=="stairs":
        return k==sum(comb(a-(b-1)*j,j) for j in range(a//b+1))
    return False


def execution(op,x,steps):
    if op!="flow":
        yield RULES[op]["title"],op,tuple(x[1:])
    else:
        for i,(label,kind,params) in enumerate(steps,1):
            yield f"{i}단계 {label}",kind,params


def fields(op,x,steps):
    proof={}
    value=x[0]
    for name,kind,params in execution(op,x,steps):
        previous=value
        value=scalar(kind,(value,*params))
        proof[name+" 입력"]=previous
        proof[name+" 결과"]=value
    return value,proof


def verify(op,x,steps,k,p):
    if type(p) is not dict or not natural(k,MAX):
        return False
    previous=x[0]
    count=0
    for name,kind,params in execution(op,x,steps):
        i=p.get(name+" 입력")
        result=p.get(name+" 결과")
        if not natural(i,MAX) or i!=previous or not check_step(kind,(previous,*params),result):
            return False
        previous=result
        count+=2
    return count>0 and len(p)==count and k==previous


def simulate(kind,x):
    """Explicit small cases. Larger flow stages use the independent inverse check."""
    a=x[0]
    b=x[1] if len(x)>1 else 2
    c=x[2] if len(x)>2 else 1
    if kind=="pack":
        return len(range(0,a,b))
    if kind=="pages":
        return int(a>0)+len(range(b,a,b-c))
    if kind=="play":
        levels,limit=0,1
        while limit<a:
            limit*=b
            levels+=1
        return levels
    if kind=="wait":
        return (a+b-1)//b*b-a
    if kind=="shift":
        if a<=2048:
            return sum(i%(b+c)<b for i in range(a))
        return a-(a//(b+c))*c-max(0,a%(b+c)-b)
    if kind=="dial":
        return a+c-((a+c)//b)*b
    if kind=="tank":
        for _ in range(x[3]):
            a=max(0,a-b)+c
        return a
    if kind=="growth":
        return sum(b**j for j in range(a))
    if kind=="stairs":
        return sum(comb(a-(b-1)*j,j) for j in range(a//b+1))
    raise Hold("flow")


def independent(op,x,steps):
    value=x[0]
    for _,kind,params in execution(op,x,steps):
        v=(value,*params)
        halt_if_bad(kind,v)
        value=simulate(kind,v)
        need(value<=MAX,"process_range")
    return value


def small(op,steps):
    if op=="flow":
        domain=((a,) for a in line_points()+reverse_points(steps))
    elif op=="play":
        domain=((a,) for a in range(1,65))
    elif op=="growth":
        domain=product(range(8),range(1,6))
    elif op=="stairs":
        domain=product(range(14),range(2,7))
    elif op=="wait":
        domain=product(range(16),range(1,9))
    elif op=="pages":
        domain=product(range(18),range(2,8))
    elif op=="shift":
        domain=product(range(15),range(1,5),range(4))
    elif op=="tank":
        domain=product((0,1,3,8),range(1,5),range(4),(0,1,2,4,7))
    elif op=="dial":
        domain=((a,b,c) for a in range(12) for b in range(1,7) for c in range(b))
    else:
        raise Hold("flow")
    return [(x,independent(op,x,steps)) for x in domain]


def line_points():
    """Training, contiguous held-out window, then sparse long-distance probes."""
    return [*range(97),*(n+offset for n in (128,256,512,1000,4096,65536,100003,999983) for offset in (-1,0,1))]


def extrapolate(program,n):
    if n<len(program["initial"]):
        return program["initial"][n]
    q,r=divmod(n-program["start"],program["period"])
    return program["initial"][program["start"]+r]+q*program["delta"]


def infer_line(samples):
    """Only numerical pairs. Infer a repeating change after an initial prefix.

    Use at least three repetitions before testing larger values. The first
    refutation closes search, so held-out values cannot tune the next choice.
    """
    ys=[v for _,v in samples[:65]]
    for start in range(9):
        for period in range(1,(len(ys)-start)//3+1):
            delta=ys[start+period]-ys[start]
            if any(ys[i]-ys[i-period]!=delta for i in range(start+period,len(ys))):
                continue
            program=dict(start=start,period=period,delta=delta,initial=ys[:start+period])
            for (n,),actual in samples[65:]:
                y=extrapolate(program,n)
                if y!=actual:
                    return dict(status="rejected",at=n,predicted=y,actual=actual)
            return dict(status="checked",**program)
    return dict(status="no_match")


def preimage(op,params,k,high):
    """Choose one endpoint of a stage preimage, not the original numeric answer.

    For cyclic operators take one of the first two turns. This is proposal
    generation only. Forward simulation is still required for every witness.
    """
    b=params[0]
    c=params[1] if len(params)>1 else 0
    if op=="wait" or op=="dial":
        if k>=b:
            return None
        offset=(-k if op=="wait" else k-c)%b
        return offset+b*int(high)
    if op=="play":
        if k>40:
            return None
        return b**k if high else b**(k-1)+1 if k else 0
    if op=="tank":
        days=params[2]
        if not days:
            return k
        difference=c-b
        floor=c+max(0,(days-1)*difference)
        if k<floor:
            return None
        return 0 if k==floor and not high else k-days*difference
    if k==0:
        return 0
    if op=="pack":
        return k*b if high else (k-1)*b+1
    if op=="pages":
        return c+k*(b-c) if high else 1 if k==1 else c+(k-1)*(b-c)+1
    if op=="shift":
        return k+(k if high else k-1)//b*c
    raise Hold("flow")


def reverse_points(steps):
    """Project local changes backwards without seeing proposals or test quantities."""
    def boundaries(op,args):
        b=args[0]
        if op=="shift":
            return (b,b+args[1],2*b+args[1])
        if op=="dial":
            return (b-args[1],b,2*b-args[1])
        if op=="tank":
            c,days=args[1:]
            return (b,c,b+max(0,b-c)*max(0,days-1))
        if op=="pages":
            return (b,2*b-args[1],3*b-2*args[1])
        if op=="play":
            return (b,b*b,b**3)
        return (b,2*b,3*b)

    found=set()
    for i,(_,op,args) in enumerate(steps):
        for center in boundaries(op,args):
            for k in (center-1,center,center+1):
                if not 0<=k<=10**9:
                    continue
                for high in (False,True):
                    n=k
                    for _,kind,p in reversed(steps[:i]):
                        n=preimage(kind,p,n,high)
                        if n is None or not 0<=n<=10**9:
                            break
                    else:
                        found.update(v for v in (n-1,n,n+1) if 0<=v<=10**9)
    return sorted(found.difference(line_points()))
