"""Outside time windows. Explicit synthetic contracts with paired boolean decomposition."""
from itertools import product
import random
import sys
from axz_p78 import emit,runtime,bench,digest,infer
from axi.task import canonical

TASKS = {
 "debt":("integers below zero","0보다 작은 정수",[-7,-2,-1,0,1,3,6,8],lambda v:v<0),
 "multiple":("integers divisible by three","3의 배수인 정수",[-6,-5,0,1,3,4,5,6],lambda v:v%3==0),
 "blank":("strings that are empty after trimming","양쪽 공백을 제거하면 빈 문자열인 항목",[" ","a","", "b "," c","\t","   ","a b"],lambda v:not v.strip()),
 "match":("strings equal to ready ignoring case","대소문자 구분 없이 ready와 같은 문자열",
          ["ready","notready","Ready"," READY","ok","READY","ReAdY","ready "],lambda v:v.lower()=="ready"),
 "nested":("objects with a negative balance field","balance 필드가 음수인 객체",
           [dict(balance=i) for i in (-8,3,5,0,-2,8,1,-1)],lambda v:v["balance"]<0),
 "missing":("objects without a code key","code 키가 없는 객체",
            [{},{"x":2},{"code":None},{"code":1},{"code":0},{"code":""},{"a":None},{"code":"Z"}],lambda v:"code" not in v)
}
NAMES = ("items","data","values")


def question(key,name,language,op):
    en,ko,_,_ = TASKS[key]
    if language=="english":
        text = f"Count {en} in {name}." if op=="count" else f"Test whether there are any {en} in {name}."
    else:
        end = "개수를 구해 줘" if op=="count" else "하나라도 있는지 참거짓을 반환해 줘"
        text = f"{name}에서 {ko}의 개수를 구해 줘." if op=="count" else f"{name}에 {ko} 중 하나라도 있는지 참거짓을 반환해 줘."
    return dict(inputs=[name],request=text)


def score(expr,key,name,op):
    _,_,values,check = TASKS[key]
    x1 = next(x for x in values if check(x))
    x0 = next(x for x in values if not check(x))
    initial = [[],[x1],[x0],[x0,x0],[x1,x1],[x0,x1]]
    extra = [[v] for v in values if v not in (x1,x0)]
    extra += [[a,b] for a,b in product(values,repeat=2) if [a,b] not in initial]
    extra += [values,values[::-1]]
    assert len(extra)==69
    def ok(seq):
        try:
            if not expr:
                return False
            v = bench.Program(expr).run({name:seq})
            if op=="count":
                if type(v) is not int or not 0<=v<=len(seq):
                    return False
                v = v>0
            return v is any(check(y) for y in seq)
        except bench.ERRORS:
            return False
    return all(map(ok,initial)),all(map(ok,extra))


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    todo = list(product(TASKS,NAMES,("english","korean")))
    random.Random(8201).shuffle(todo)
    rows = {}
    with runtime() as (child,ms):
        for i,(key,name,lang) in enumerate(todo):
            for op in ["any","count"][::(-1)**i]:
                expr,h = infer(question(key,name,lang,op))
                a,b = score(expr,key,name,op)
                rows.setdefault((op,lang),[]).append([key,name,a,b,digest(expr) if expr else None,h])
        for (op,lang),r in sorted(rows.items()):
            emit(method=op+"_"+lang,tested=len(r),missed=sum(not x[3] for x in r),
                 accepted=sum(x[2] for x in r),wrong=sum(x[2] and not x[3] for x in r),
                 columns="family,variable,six_checks,additional_test,expression_sha256,usage",rows=r)
