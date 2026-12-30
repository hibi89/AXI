# AXI 미등록 과제의 첫 해결 · NEW-01~03

2026-12-30 20:19:29~23:19:29 KST · 출발점 [1ec1bdc](https://github.com/hibi89/IL-LABS-VonNeumann/tree/1ec1bdc4afe588d2ae732b6523e2e83a08e28b99) · [제품과 실험 기준](AXI_COMPLETION_PLAN.md)

기존 등록 계약을 동원하지 않는다. 첫 해결은 한 프로젝트의 별도 시험을 전부 통과한 경우만 센다. 프로그램의 영향 범위는 공개 합성 사본으로 한정하고 생성된 코드를 Python으로 실행하지 않는다. 동일 작성자의 개발 시험이며 독립 감사나 목표 GPU 시험과 구분한다. 작업이 실행됐다는 사실과 후보가 정답이라는 사실은 다르다. 시간은 러너 대기와 모델 준비, 실제 계산을 구분한다. 사용자가 허용한 공개 표준 러너만 쓰고 유료 자원·예약·중앙 브랜치·배포·사용자 PC는 사용하지 않는다.

### 사전 기준

- 과거 backend40과 별도인 정수·문자열·목록 프로젝트를 두 묶음으로 고정한다. 의도한 출력, 변수, 현재 식과 최대 네 개의 교정 예시를 제안 측에 준다. 별도 정답·검사와 달라진 업무 정책은 평가기만 사용한다. 입력 및 채점기 변경은 새 판본으로 표시한다.
- 직접 생성, 원래 구조를 보존한 부분 수정, 예시로 맞춘 제한 탐색, 결합 방법을 비교한다. 초기 모델 조건은 동일 Qwen3 0.6B Q8_0, b6500 CPU, 문맥 1024, 생성 96토큰, 시드 42, 온도 0, 질의당 최대 1회·60초다. 정답 검사로 후보를 고르지 않는다. 고정 예시와 별도 검사 사이의 차이, 과잉 보류와 오채택, 생성 실패, 호출과 실행시간을 기록한다. 운영 반영은 하지 않는다.
- 먼저 작은 합성 프로젝트에서 실패를 재현하고 같은 제한에서 방법을 실험한다. 이후 미리 분리한 다른 문제 유형에 동결된 방법을 적용한다. 새 프로젝트 판정과 같은 식의 반복 적용을 나눠 보고한다. 오채택 발생 시 그 방법을 자동 적용으로 올리지 않는다.

## AXZ-P107 · 새 연구 환경 확인

공개 표준 호스팅 실행기와 기존 연구용 사본 유무를 확인한다. 별도 작업 지시 파일이 수정될 때만 실행한다.

[이전 결과](../reports/52739313389/summary.md)

## AXZ-P108 · 두 묶음의 프로젝트·오류·입력 고정

12개 개발 유형과 별도 12개 전이 유형. 기존 정산·백엔드 등록을 사용하지 않는 단일 함수형 프로그램이다. 교정 예시는 실패가 최소 하나 포함되도록 고르고 별도 60입력과 겹치지 않게 한다. 채점용에도 실제 결함이 나타나도록 구성했으므로 무작위 현장 표본이 아니다. 규칙·자료형·목표의 차이로 유형을 구분하며 기본 연산은 겹친다. 전이 묶음은 고정 후 방법을 선택할 때 정답을 사용하지 않는다.

[이전 결과](../reports/52739527515/summary.md)

## AXZ-P109 · 실모델의 전체 재작성과 부분 교정 대조

고정한 첫 12개 프로젝트에서 입력 변수·원래 식·예시 4개를 동일하게 제공한다. 전부 다시 쓰거나, 중간 식을 작은 상수·변수로 대체해 예시 통과가 늘어나는 구간만 고쳐 보게 한다. 개선되는 구간이 없으면 전체를 요청한다. 10901 순서로 두 조건을 교차한다. 각 1회, 실행 장애 발생 시 실제 Session이 이후 호출을 보류한다. 예시 4개와 분리된 60개 모두 맞아야 정답이다. 테스트 결과를 모델에 전달하지 않는다. Windows 통신 차단은 미검증이다.

[이전 결과](../reports/52739738640/summary.md)

## AXZ-P110 · 모델 없이 한 곳만 수정하는 탐색

개발 12개에 정해진 연산·비교·순서·상수·변수 치환과 추가 감싸기·경계·올림 연산을 대조한다. 교정 입력 네 개를 맞히는 첫 후보와 유일 후보를 각각 확인한다. 유형 이름이나 채점 정답을 후보 생성에 쓰지 않는다. 후보 수 512개 상한, 해석기 검증·점수·채택 실패를 포함한다. 실험 후 설계한 문법이므로 전이 12개는 아직 채점하지 않는다.

[이전 결과](../reports/52740104723/summary.md)

## AXZ-P111 · 개발군 교차 3회 · 첫 해결의 호출 절감과 오채택

전체 모델 생성, 제한 탐색 우선 후 모델, 모델 우선 후 제한 탐색을 양쪽 OS에서 각 3회 측정한다. 예시 4개를 통과할 때까지만 다음 경로를 허용하며 모두 최대 한 번의 모델 호출이 가능하다. 미리 계산한 결과를 조건 간에 공유하지 않는다. 과제 순서 11101~11103, 조건 순환이다. 예시 검사 비용 포함, 모델 사전 준비 시간 제외다. 탐색 우선이 최종 통과 수를 줄이거나 오채택을 늘리면 자동 채택을 금지한다. 시간·호출 절감은 같은 품질에서만 판단한다.

[이전 결과](../reports/52740244725/summary.md)

## AXZ-P112 · 다른 12종의 동결 대조 3회

P108에서 미리 분리한 transfer에 P111의 동일한 trial을 사용한다. 코드·모델·예시 수·시간 상한은 바꾸지 않는다. 과제 순서 11201~11203, 두 OS에서 각 3회. 오채택·보류를 포함한다. 이 결과를 본 뒤에 만드는 변경은 이 묶음의 개발용 재검사로만 분류한다.

## 2026-12-30 20:35 KST · NEW-01/02 최초 수정 경로 대조

[최근 실험](../reports/52740901035/summary.md) · [방법과 실패 이력](AXI_METHOD_LAB.md)

NEW-01~02에서 등록 답이 없는 제한된 식 수정 24종을 분리해 고정하고 3번씩 두 OS에서 시험했다. 첫 12종에서 전체 재작성 4/12, 탐색 우선 10/12였다. 다음 12종에서 탐색 우선 10/12지만 오채택 1건이 남았다. 다음 P113에서 후보들이 서로 다른 답을 내는 사례로 추가 질의를 비교한다. 기존 작업판에 기본 적용하지 않았다. 23:19 KST까지 연구 진행 중이다.


## AXZ-P113 · 후보가 갈리는 입력만 추가로 묻는 방법

실모델을 뺀 제한 탐색의 전체 후보를 대상으로 P108의 예시와 검사에 쓰이지 않은 32개 입력을 따로 만든다. 정답을 모른 채 무작위·짧은 순·서로 다른 결과를 내는 후보 쌍 수가 많은 순으로 0~2개를 고른다. 답은 사용자 대신 합성 함수가 반환한다. 정답 제공 비용은 질문 수로 명시한다. 예시를 만족하는 첫 식만 채점하며 후보가 없으면 보류한다. 앞서 공개된 두 묶음의 탐색이다.

[이전 결과](../reports/52741732462/summary.md)

## AXZ-P114 · 후보 전체가 틀린 경우를 포함한 추가 검산 48회

후보를 바꾸지 않고 각 과제의 기존 64개를 제외한 영역에서 seed 11401~11448로 32개씩 뽑는다. 예시와 분리한 정답 중 추가 질문한 값만 선택에 쓴다. 후보 불일치, 무작위 1·2·4개, 길이·부호·순서·값의 다양성 1·2·4개, 불일치와 추가 1개를 비교한다. missed는 틀린 후보를 채택한 횟수다. 24개 과제의 반복이며 독립 1,152개 과제가 아니다.

[이전 결과](../reports/52741901404/summary.md)

## AXZ-P115 · 기존 식의 모양을 넘어선 제한 정수식 조합

입출력 정수·입력 3개 이하인 두 묶음의 부분집합만 대상으로 한다. 변수와 0·1·2, 7가지 이항 연산을 깊이 2까지 조합한다. 교정 예시와 원래 연산의 종류로 후보를 정렬한 뒤 AXI 해석기로 확인한다. 한 곳 편집만, 조합만, 합친 후보에서 불일치 질문 0~2회 비교. 질문 답은 합성 함수로 받는다. 집계 시간은 후보 생성·채점 모두 포함한다. 범위를 넓혀 과적합이 커지는지도 함께 본다.

[이전 결과](../reports/52742184599/summary.md)

## AXZ-P116 · 동일 결과 후보의 중복 투표를 줄이고 유한 범위 전수 확인

정수 9계약에서 32개씩 48개의 다른 질의 후보 묶음을 둔다. 표현식 수를 그대로 반영한 분할, 같은 예측 벡터를 합친 분할, 첫 후보와 가장 많이 갈리는 질문, 무작위를 각각 1~4회 비교한다. safe 조건은 후보의 예측이 주어진 32개에서 여전히 다르면 보류한다. 선택한 식은 사전에 정한 유한 입력 전체에서 별도로 재검사하며 오류 하나면 틀린 후보로 센다. 검사는 선택에 쓰지 않는다. 이 유한 입력에는 이미 본 예시가 포함된다.

[이전 결과](../reports/52742417204/summary.md)

## AXZ-P117 · 처음 보는 정수 업무 12개에서 호출·질문·오답 비교

P116까지의 탐색과 challenge_safe(최대 두 답)를 고정한다. 직접 생성, 단일 편집, 조합 포함, 질문 추가, 남는 질문을 임의 검사에 쓰기의 5개 경로에서 후보가 없을 때만 모델을 1회 사용한다. 모드별 별도 호출, 순서 교대 3회. 공개 예시 4개 중 원본 실패 최소 하나를 보장한다. 정답 함수는 합성 사용자 응답과 평가 전용이며 질문 후보 32개와 예시를 뺀 전 범위를 사후 평가한다. 동일 저자의 공개 과제로 외부 검수가 아니다. 세부 열은 과제·판정·경로·호출·질문·후보 수·해결 ms.

[이전 결과](../reports/52742850860/summary.md)

## AXZ-P118 · 실행 실패 분리 · 같은 러너에서 경로와 스레드 교차

P117 각 회 첫 문제의 직접 생성 프롬프트를 쓴다. 영문·한글·한글·영문 폴더 순서, CPU 스레드 1·4 교대. 실행마다 별도 프로세스, OS별 24회. 종료값, 표준 출력 크기와 정규화 지문, 시간 표기만 수집한다. 특정 장치에서의 연관성만 확인하며 원인으로 단정하지 않는다.

[이전 결과](../reports/52743569801/summary.md)

## AXZ-P119 · BASE06 · 실제 저장 경계와 중단

합성 임시 폴더 안팎의 대조 파일을 고정한다. 정상 출력·원장·객체 일치, 미승인 경로와 작업·기존 대상·링크 거부, 자료에 든 지시 무시, 취소 및 파일 생성 직전 ENOSPC 주입을 시험한다. 호스트의 실제 디스크는 채우지 않는다.

[이전 결과](../reports/52743893657/summary.md)

## AXZ-P120 · APP04 · 선택한 합성 파일만 열기

기존 repair 모듈의 CSV/JSON 원본과 단일 거래처 대조를 결합한다. 탐색 24항목, 파일당 8KiB·선택 총 16KiB, 폴더와 이름 고정. 복사 중 변경, 무단 선택, 하드링크·캐시·바이너리, 초과 입력을 대조한다. Python 감사 훅은 선택 동안의 동작을 관찰하며 OS 격리를 대신하지 않는다.

[이전 결과](../reports/52743999125/summary.md)

## AXZ-P121 · APP05·07 · 중복 기준 선택과 최소 변경 검토

기존 repair.draft에 P01 읽기 결과와 외부에서 확정한 요구·권한·판본을 묶는다. 모호한 요구, 단위·충돌 기준 불일치, 자료 속 지시문을 거부한다. 기존 전표 기준, 변경 초안 및 요구 수정의 차이와 원본 미변경을 확인한다. 이 시험은 승인·실행을 하지 않는다.

[이전 결과](../reports/52744086163/summary.md)

## AXZ-P122 · APP06 · 합성 Python 두 프로그램의 Linux 격리 확인

Linux 전용. Landlock ABI≥3으로 사본만 읽기, 쓰기와 실행 파일 접근 거부, seccomp 소켓 차단, 자원 상한과 부모의 시간·취소 처리. 독립적으로 재구성한 기존 두 고정 프로그램만 실행한다. 사용자 코드·모델 출력 실행은 허용하지 않는다. 한 바이트가 다르면 거부한다. Windows는 해당 격리 미실행이며 일반 자식으로 대체하지 않는다.

[마지막 실행 결과](../reports/52744201408/summary.md)

## 2026-12-30 20:52 KST · NEW-02/03 중간 저장 · 대기

[실험 기록](AXI_FIRST_SOLUTION_LAB.md) · [새 12개 비교](../reports/52742850860/summary.md) · [격리 결과](../reports/52744201408/summary.md)

20:19 KST부터 약 33분 진행 후 요청에 따라 조기 중지했다. 이번 연구용 Actions 워크플로를 제거했다. 자동 재개하지 않는다. 앞선 진행 중 표시는 당시 기록이다.

- 새 합성 정수 업무 12개에서 Linux CPU 3회 모두 직접 생성은 3개 통과·12호출, 탐색과 최대 두 질문은 7개 통과·4호출이었다. 온도 계산 오답 1개, 보류 4개가 남아 자동 적용하지 않는다. Windows 모델 첫 호출 종료는 다음 러너에서 재현되지 않았고 원인 미확인이다.
- BASE06·APP04 임시 파일 경계 시험을 마쳤다. A·B의 읽기와 변경 미리보기를 확인했다. 격리된 원본 실행은 Linux 고정 합성 자료만 확인했다. Windows 격리, GPU, 실사용 프로젝트, 독립 검수는 미실행이다. 배포판 변경은 없다.
- 다음은 **P123 / APP07~08**이다. 기존 D03의 150/2 → 250/3을 동일 입력으로 사본 전후에 확인하고 D05·06·08과 단일 거래처·잘못된 CSV를 대조한다. 승인·복귀와 B의 AXNODE 전이는 이후에 검증한다. APP03-05~06 공통 경로도 미완료다. 재개 시 별도 실행 허용 범위와 종료된 실험 진입점의 시간 제한부터 확인한다.

<details><summary>중단 당시 작성 중이던 P123 비교 코드 · 실행·검증 전, 채택 전</summary>

```python
"""Compare independent expected results against the exact paired fixture inputs."""
import csv
import io
import json
import hashlib
from pathlib import Path
from axi.task import digest,require,canonical
from axi.repair import PROJECTS
from mission_plan import edited
from mission_runner import execute

CASES = Path(__file__).resolve().parents[1]/"docs/settlement_cases.v1.json"


def book():
    return json.loads(CASES.read_bytes())


def cases():
    doc = book()
    for item in doc["cases"]:
        y = item["expected"]
        yield item["id"],doc["inputs"][item["input"]],[y["status"],y["total_cents"],y["count"]]


def render(project,rows):
    if project=="A":
        value = io.StringIO(newline="")
        table = csv.writer(value,lineterminator="\n")
        table.writerow(["vendor","receipt","cents"])
        table.writerows(rows)
        return {"input.csv":value.getvalue().encode()}
    return {"imports/invoices.json":canonical([dict(shop=v,ref=r,minor=n) for v,r,n in rows]).encode()}


def panel(project,baseline):
    for key,rows,expected in cases():
        yield key,render(project,rows),expected
    single = json.loads(baseline["single.json"])
    yield "single",render(project,single["rows"]),single["expected"]
    yield "empty",render(project,[]),["OK",0,0]
    if project=="A":
        yield "bad_amount",render(project,[["a","a","?"]]),["INVALID",None,None]
        yield "missing",{"input.csv":b"receipt\nX\n"},["INVALID",None,None]


def evaluate(lib,project,baseline,stage):
    code = PROJECTS[project][0]
    source = (baseline if stage=="original" else edited(project))[code]
    proof = {}
    for key,inputs,expected in panel(project,baseline):
        status,out = execute(lib,{code:source.encode(),**inputs},project,stage)
        require(status=="DONE","program not run")
        proof[key] = dict(input=hashlib.sha256(next(iter(inputs.values()))).hexdigest(),expected=expected,
                          actual=out,matched=canonical(out)==canonical(expected))
    return proof


def compare(before,after):
    require(set(before)==set(after) and {"D03","D05","D06","D08","single","empty"}<=set(before),"case list")
    for key,row in before.items():
        current = after[key]
        require((row["input"],canonical(row["expected"]))==(current["input"],canonical(current["expected"])),"case changed")
        for r in (row,current):
            require(r["matched"] is (canonical(r["expected"])==canonical(r["actual"])),"judgment")
        if key in ("D02","D04"):
            require(row["matched"],"receipt baseline")
        else:
            require(current["matched"],"regression")
    require(before["D03"]["actual"]==["OK",150,2] and after["D03"]["actual"]==["OK",250,3],"not reproduced")
    require(before["single"]["matched"] and before["empty"]["matched"],"bad baseline")
    return digest([before,after])
```

</details>
