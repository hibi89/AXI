"""Propose edits without importing, evaluating or running the selected program."""
import ast
import difflib
import itertools
import operator
import re
from .task import require

OPS={"+":(ast.Add,operator.add),"-":(ast.Sub,operator.sub),"*":(ast.Mult,operator.mul),
     ">":(ast.Gt,operator.gt),">=":(ast.GtE,operator.ge),"<":(ast.Lt,operator.lt),
     "<=":(ast.LtE,operator.le),"==":(ast.Eq,operator.eq),"!=":(ast.NotEq,operator.ne)}
ORDER={"이상":">=","초과":">","이하":"<=","미만":"<"}
TRANS={"더하기":"+","더해":"+","합계":"+","빼기":"-","빼줘":"-","차이":"-","곱하기":"*","곱해":"*","곱":"*"}
BOUNDARY=r"(?:(?:기준|조건|판정|비교|경계)(?:을|를|은|는)?\s*)?(-?[0-9]{1,8})\s*(?:원|점|개|명|회|초|분|일)?\s*(이상|이하|초과|미만)(?:(?:일|인)\s*(?:때|경우)(?:만)?|이면|면)?(?:\s*(?:참|통과|합격|허용|True))?"
TAIL=r"(?:\s*(?:으?로|하게|가 되도록|이 되도록|로 되도록))?(?:\s*(?:바꿔|고쳐|수정해|변경해|판정해|계산해|해)(?:\s*(?:줘|주세요))?)?[.!]?"
PREFIX=r"(?:(?:함수\s+)?([A-Za-z_가-힣][\w]*)\s*(?:함수(?:를|는|에서)?|에서|은|는|을|를)\s+)?"
TEXT=r'[“"]([^"\n“”]{1,240})[”"](?:을|를)?\s*[“"]([^"\n“”]{0,240})[”"](?:으?로)\s*(?:변경해|바꿔|고쳐|수정해)(?:\s*(?:줘|주세요))?[.!]?'

def difference(old,new):
    return "".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
                   fromfile="before",tofile="after",n=2))[:7000]

def edit_text(source,instruction):
    match=re.fullmatch(TEXT,instruction)
    require(match is not None,'“기존 문장”을 “새 문장”으로 바꿔 줘 형식으로 요청하세요.')
    old,new=match.groups()
    require(old!=new and source.count(old)==1,"원문이 정확히 한 번 나와야 합니다.")
    left,_,right=source.partition(old)
    after=left+new+right
    require(after==source.replace(old,new,1) and after!=source,"변경을 확인할 수 없습니다.")
    return after,"일치한 문구 1개를 바꾸고 나머지 부분이 그대로인지 확인했습니다.",{"kind":"literal","from":old,"to":new}

def atom(node,params):
    if isinstance(node,ast.Name) and node.id in params:
        return node.id
    if isinstance(node,ast.Constant) and type(node.value) is int and abs(node.value)<=100000000:
        return node.value
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub) and isinstance(node.operand,ast.Constant):
        n=atom(node.operand,params)
        return -n
    raise ValueError("정수와 함수 매개변수로 이루어진 식만 검사합니다.")

def locate(tree,name):
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and (not name or n.name==name)]
    require(len(funcs)==1,"수정할 함수가 하나여야 합니다. 예를 들어 ‘eligible 함수를 100 이상으로 고쳐 줘’라고 적으세요.")
    fn=funcs[0]
    a=fn.args
    require(not (fn.decorator_list or a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.posonlyargs)
            and 1<=len(a.args)<=2,"장식자나 기본값 없이 인수가 한두 개인 함수를 선택하세요.")
    params=[p.arg for p in a.args]
    body=fn.body
    if ast.get_docstring(fn) is not None:
        body=body[1:]
    require(len(body)==1 and isinstance(body[0],ast.Return),"한 줄의 return 식 한 개를 가진 함수만 지원합니다.")
    expr=body[0].value
    if isinstance(expr,ast.Compare) and len(expr.ops)==1:
        left,op,right=expr.left,expr.ops[0],expr.comparators[0]
    elif isinstance(expr,ast.BinOp):
        left,op,right=expr.left,expr.op,expr.right
    else:
        raise ValueError("단일 정수 비교나 덧셈, 뺄셈, 곱셈만 수정합니다.")
    sign=next((s for s,(kind,_) in OPS.items() if type(op) is kind),None)
    require(sign and expr.lineno==expr.end_lineno,"한 줄짜리 비교나 사칙연산 중 지원하는 식을 선택하세요.")
    return fn.name,params,expr,(atom(left,params),sign,atom(right,params))

def compute(expr,values):
    l,s,r=expr
    return OPS[s][1](values.get(l,l),values.get(r,r))

def parse_cases(raw,n):
    results={}
    for line in raw.strip().splitlines():
        if not line.strip():continue
        parts=re.split(r"\s*(?:->|→|=>)\s*",line.strip())
        require(len(parts)==2,"검사 예시는 100 → 참 또는 3,4 → 12처럼 한 줄씩 적으세요.")
        args=tuple(int(v) for v in parts[0].split(","))
        require(len(args)==n and max(map(abs,args))<=100000000,"함수 인수 수와 예시 범위를 확인하세요.")
        out=parts[1].strip().lower()
        value=True if out in ("참","true","예") else False if out in ("거짓","false","아니요") else int(out)
        require(args not in results,"같은 입력에 중복된 예시가 있습니다.")
        results[args]=value
    require(len(results)<=100,"검사 예시는 최대 100개입니다.")
    return results

def same(a,b):
    return type(a) is type(b) and a==b

def repair(source,request,cases="",reuse=None):
    require(len(source.encode())<=160000 and len(request)<=800 and len(cases)<=6000,"입력 크기를 줄여 주세요.")
    q=request.strip()
    m=re.fullmatch(PREFIX+"(?:"+BOUNDARY+"|("+("|".join(TRANS))+r")|((?:검사\s*)?예시(?:대로|에 맞게)|지난번처럼))"+TAIL,q)
    if not m:
        # Never discard a target name or an unrecognized qualification.
        raise ValueError("수정 목적을 확인해 주세요. 예시  ‘100 이상으로 고쳐 줘’  ‘곱하기로 바꿔 줘’  ‘예시대로 고쳐 줘’")
    name,num,relation,arith,mode=m.groups()
    tree=ast.parse(source)
    require(sum(1 for _ in ast.walk(tree))<14000,"프로그램이 너무 큽니다.")
    fn,args,expr,before=locate(tree,name)
    tests=parse_cases(cases,len(args))
    is_cmp=before[1] not in ("+","-","*")
    require((is_cmp and len(args)==1 and before[0]==args[0] and type(before[2]) is int)
         or (not is_cmp and len(args)==2 and before[0]==args[0] and before[2]==args[1]),
            "한 인수와 정수 기준의 비교 또는 두 인수를 순서대로 쓰는 산술 함수만 검사합니다.")
    basis="요청에서 읽은 기준"
    if mode=="지난번처럼":
        require(reuse and reuse.get("kind")=="python" and reuse["arity"]==len(args) and
                reuse["was"]==before[1] and (not is_cmp or reuse["limit"]==before[2]),"이전 수정의 조건과 일치하지 않습니다.")
        sign=reuse["sign"]
        target=reuse["target"]
        basis="승인한 경험에서 불러온 조건"
    elif mode:
        require(len(tests)>=2,"예시에서 조건을 찾으려면 서로 다른 입력을 2개 이상 적으세요.")
        signs=list(ORDER.values())+["==","!="] if is_cmp else ["+","-","*"]
        keep=[s for s in signs if all(same(compute((args[0],s,before[2]),dict(zip(args,x))),y) for x,y in tests.items())]
        if len(keep)>1:
            pool=sorted(set([-1,0,1,2,3]+([before[2]+i for i in (-1,0,1)] if is_cmp else [])))
            for point in itertools.product(pool,repeat=len(args)):
                guesses=[compute((args[0],s,before[2]),dict(zip(args,point))) for s in keep]
                if len(set(guesses))>1:
                    raise ValueError("여러 풀이가 남습니다. 다음 입력의 기대값도 알려 주세요. "+", ".join(map(str,point)))
        require(len(keep)==1,"예시를 모두 만족하는 후보가 없습니다. 입력과 기대값을 확인하세요.")
        sign=keep[0]
        target=before[2] if is_cmp else None
        basis="검사 예시가 모두 일치하는 유일한 연산자"
    else:
        require(bool(relation)==is_cmp,"요청과 원래 식의 종류가 일치하지 않습니다.")
        sign=ORDER[relation] if relation else TRANS[arith]
        target=int(num) if relation else None
    require(sign in OPS and (sign not in ("+","-","*"))==is_cmp,"연산자 불일치")
    goal=(args[0],sign,target if is_cmp else args[1])
    require(before!=goal,"이미 요청한 식과 같습니다.")
    raw=source.encode().splitlines(keepends=True)
    i=expr.lineno-1
    replacement=" ".join(map(str,goal))
    raw[i]=raw[i][:expr.col_offset]+replacement.encode()+raw[i][expr.end_col_offset:]
    changed=b"".join(raw).decode()
    parsed=ast.parse(changed)
    new=locate(parsed,fn)[-1]
    require(new==goal,"수정 위치 검증 실패")
    expected=ast.parse(replacement,mode="eval").body
    target_fn=next(a for a in tree.body if isinstance(a,ast.FunctionDef) and a.name==fn)
    target_fn.body[-1].value=expected
    require(ast.dump(tree)==ast.dump(parsed),"수정 범위 밖 변화가 있습니다.")
    compile(parsed,"<checked-copy>","exec",dont_inherit=True)
    # Independent integer oracle, separate from operator evaluation.
    def oracle(x):
        a=x[0]
        if is_cmp:
            direction=(a>target)-(a<target)
            return direction in {">":[1],">=":[0,1],"<":[-1],"<=":[-1,0],"==":[0],"!=":[1,-1]}[sign]
        b=x[1]
        return {"+":sum(x),"-":sum((a,-b)),"*":a*b}[sign]
    edge={-1,0,1,2,5,12}
    if is_cmp:
        for threshold in (before[2],target):
            edge.update(threshold+i for i in range(-2,3))
    points=set(itertools.product(sorted(edge),repeat=len(args)))|set(tests)
    changes=[]
    for x in sorted(points):
        env=dict(zip(args,x))
        old=compute(before,env)
        updated=compute(new,env)
        require(same(updated,oracle(x)) and (x not in tests or same(updated,tests[x])),
                "요청과 검사 예시가 충돌합니다. 확인할 입력 "+str(x))
        if not same(old,updated):
            changes.append([list(x),old,updated])
    require(changes,"원래 식이 틀리는 사례를 찾지 못했습니다.")
    if mode and mode!="지난번처럼":
        require(any(tuple(c[0]) in tests for c in changes),"제시한 예시로 오류가 재현되지 않습니다.")
    rule=dict(kind="python",was=before[1],limit=before[2] if is_cmp else None,sign=sign,
              target=target,arity=len(args))
    x,y,z=changes[0]
    report=(f"{fn}  ·  {basis}\n식 검사 {len(points)}개 통과  ·  입력한 예시 {len(tests)}개\n"
            f"변경 사례  {x}  →  {y} 에서 {z}\n"
            "정수 식과 구문만 검증했습니다. 파일의 코드를 실행하지 않았습니다.")
    return changed,report,rule
