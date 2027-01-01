"""A bounded migration of receipt-key code, with distinct adapters for CSV and JSON."""
import ast
from .task import require
from .repair import PROJECTS,edit_expression,checksum
from .backend import compile_plan,apply

ASK="거래처마다 전표 번호를 따로 세 줘"
INTENTS={ASK,"거래처와 전표 번호가 모두 같을 때만 중복으로 처리해 줘","거래처별로 전표 번호를 따로 세 줘"}
METHOD={"kind":"receipt_key","identity":["vendor","receipt"],"conflict":"hold","amount":"integer cents","edition":1}

def migration(source,q,reuse=None):
    if q=="중복을 빼 줘":
        raise ValueError("전표 번호가 회사 전체에서 유일한가요? 같은 전표를 거래처별로 나누면 예시 합계가 150에서 250으로 바뀝니다.")
    if reuse:
        require(reuse==METHOD,"승인한 정산 규칙의 범위가 다릅니다.")
    else:
        require(q in INTENTS,"거래처와 전표를 함께 쓰는지 확인해 주세요.")
    clean=source.replace("\r\n","\n")
    choices=[(key,val) for key,val in PROJECTS.items() if clean==val[1]]
    require(len(choices)==1,"검토된 A 또는 B 정산 코드와 다릅니다. 키 추가 및 다른 프로젝트는 자동으로 고치지 않습니다.")
    project,(path,original,target,receipt,vendor)=choices[0]
    fixed=edit_expression(original,target,receipt,vendor)
    def assignment(text):
        matches=[v for v in ast.walk(ast.parse(text)) if isinstance(v,ast.Assign)
                 and isinstance(v.targets[0],ast.Name) and v.targets[0].id==target]
        require(len(matches)==1,"중복 키 식을 결정할 수 없습니다.")
        n=matches[0].value
        fields=n.elts if isinstance(n,ast.Tuple) else [n]
        require(all(isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Constant) for x in fields),"키 표현식 불일치")
        return [x.slice.value for x in fields]
    require(assignment(original)==[receipt] and assignment(fixed)==[vendor,receipt],"키 변경 범위가 다릅니다.")
    report=[]
    for identity in ("receipt","vendor_receipt"):
        probe=dict(identity=identity,conflict="hold",rows=[
            dict(vendor=v,receipt=t,cents=a) for v,t,a in (("x","A",100),("x","A",100),("x","B",50),("y","A",100))])
        outcome=apply(probe,compile_plan(probe))
        report.append([outcome["total_cents"],outcome["count"]])
    require(report==[[150,2],[250,3]],"비교 결과가 예상과 다릅니다.")
    if "\r\n" in source:
        require(source==clean.replace("\n","\r\n"),"줄바꿈 방식이 섞여 있습니다.")
        fixed=fixed.replace("\n","\r\n")
    return fixed,(f"정산 {project}  ·  {path}\n중복 키   {receipt} → {vendor} + {receipt}\n"
        "고정 사례로 두 정책을 비교했습니다. 150센트 2건 → 250센트 3건\n"
        "동일 키의 금액 충돌은 전체 보류합니다. 정수 센트와 두 열의 의미를 확인하세요.\n"
        "원본은 실행하지 않았습니다. 해당 코드의 사본만 만들며 별도 설정 파일은 수정하지 않습니다."),METHOD.copy()
