# 정적 검토에서 제어 흐름 두 규칙 추가

2026-12-26 21:57 KST · [검증 ZIP](../../packaging/AXI-1106d49.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 7be7623712c53e1e86ccec5029f1cc9ffbdb556f3924a67f9b3dd38dbab64e14. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[1106d4959](https://github.com/hibi89/AXI/actions/runs/51949151213/job/160616906525)|windows-2022|488|1|350.313|
|[1106d4959](https://github.com/hibi89/AXI/actions/runs/51949151213/job/160616906723)|ubuntu-24.04|418|71|128.386|
|[4ac65c503](https://github.com/hibi89/AXI/actions/runs/51949634088/job/160618416850)|windows-2022|491|1|591.106|
|[4ac65c503](https://github.com/hibi89/AXI/actions/runs/51949634088/job/160618417073)|ubuntu-24.04|420|72|131.916|

[기준](../../docs/QA_FLOW_V1.md) · [사전 고정 사례](../../benchmarks/flow40/cases.json) · [비교 실행](https://github.com/hibi89/AXI/actions/runs/51949645112) · [검사 코드](../../ci/flow40.py)

f9a2e9325cb69608ff7035bb0064549e17dc385b에서 정한 줄과 규칙 이름을 4329ab966bb2c492f79224536f0c19c1a9ba0d04에서 Python 3.11로 python -I -B ci/flow40.py 실행해 비교했다. 두 OS에서 같은 40건의 결과를 얻어 한 벌을 남겼다.

|합성 사례|기본 다섯 규칙|선택형 일곱 규칙|
|---|---:|---:|
|직전 문장 뒤의 직접 도달 불가 12건|0/12|12/12|
|finally 탈출 8건|0/8|8/8|
|경고가 없어야 하는 20건|20/20|20/20|

결과 기준은 검토 항목 전체가 예상과 같은 경우다. 두 버전 모두 입력함수와 외부 모델을 실행하지 않고 원장에서 HTML 표까지 확인했다. 기존 규칙 다섯 개와 새 항목을 함께 찾는 회귀 검사, 승인 전 취소와 접수, ZIP 명령행도 확인했다. 제어 흐름 문제에 한정해 준비한 공개 소표본이다. 일반 코드 검수나 모든 경로의 도달 가능성에 대한 점수가 아니다.
