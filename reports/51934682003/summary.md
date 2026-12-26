# 질문 선택 정책의 제품 적용과 Windows 회귀 검사

[사용법](../../packaging/OFFLINE.md) · [검증 ZIP](../../packaging/AXI-caa863f.zip) · [원시 결과](results.json) · [시험 경로](../../tests/test_native_questions.py)

SHA-256 083920ce83a5a514378a47d428643a3a3487d3b7f4e3e6d07fa21876103a8482

## 실험과 구현

1. [강한 고정 질문 비교](../51932811443/summary.md)에서 자동 질문만 쓰던 버전은 72조건 중 5개를 보류했다. 동일 답일 때 고정 질문으로 보완한 D는 72건을 맞혔다. 고정 질문 B에 비해 실제 추가 답은 56건에서 48건으로 줄었다.
2. [다른 입력 분포](../51933354829/summary.md)에서 D는 277/288이었다. 남은 11건은 모두 목록 길이에서 정수 인수를 빼고 음수를 0으로 바꾸는 식에서 발생했다.
3. [후보 실험](../51933588249/summary.md)에서 E는 첫 정답이 모두 같을 때 기존과 다른 답을 낼 후보가 많은 입력을 우선한다. 동률이면 더 많은 답으로 갈리는 질문을 고른다. 개발 72조건은 72개, 앞선 288조건은 288개, 새 시드 288조건은 288개를 맞혔다. 마지막 분할에서 D는 283개를 맞혔다. 추가 답 비용은 보류를 두 건으로 계산하면 151에서 145로 줄었다.
4. 실제 코드에서는 후보 실험용 대체 함수를 호출하면 실패하도록 했다. 제품 소스와 후보 ZIP, 최종 ZIP을 새 프로세스에서 실행해 질문 순서와 판정의 해시를 비교했다. 세 분할의 결과가 각각 후보 실험과 같았다. 최초 정답이 하나뿐이면 질문은 제시해도 초안을 확정하지 않는다.

**해석 범위** · 같은 12개 식을 조합한 공개 시험이다. 무제한 문제 해결률, 모델 대비 속도나 독립 사용자 품질로 해석하지 않는다. 상한·구간 예외 13조건 중 기존 검증 네 건을 통과한 10조건에서 오답이 게시됐다. 첫 세 예제의 답이 서로 다른 이 시험에서는 동일 정답을 처리하는 개선이 보호 수단이 되지 않는다. 큰 입력을 하나 더 넣는 실험도 상한 50000을 놓쳤다. 해당 예외 시험은 D의 ZIP에서 수행했다.

## 실행기와 결함

7ffd0bfc6c7f9aa67c08a383f7482a492dfeeef9에서 Python 3.11로 python -I -m unittest discover -s tests -v 실행. [기준 실행](../51931241537/summary.md)의 416개 검사와 이후 추가된 이름을 대조했다. 표의 취소는 통과·생략 수에 포함하지 않았다.

|커밋|실행기|결과|통과|생략|초|
|---|---|---|---:|---:|---:|
|[2784488b8](https://github.com/hibi89/AXI/actions/runs/51932653798/job/160564973870)|windows-2022|cancelled|—|—|—|
|[2784488b8](https://github.com/hibi89/AXI/actions/runs/51932653798/job/160564974161)|ubuntu-24.04|success|371|46|174.372|
|[34c727b8f](https://github.com/hibi89/AXI/actions/runs/51932990641/job/160566033177)|ubuntu-24.04|success|372|47|154.62|
|[34c727b8f](https://github.com/hibi89/AXI/actions/runs/51932990641/job/160566033437)|windows-2022|cancelled|—|—|—|
|[8442a66d3](https://github.com/hibi89/AXI/actions/runs/51933330414/job/160567121568)|windows-2022|cancelled|—|—|—|
|[8442a66d3](https://github.com/hibi89/AXI/actions/runs/51933330414/job/160567121877)|ubuntu-24.04|success|375|48|134.825|
|[8a94dc417](https://github.com/hibi89/AXI/actions/runs/51933737687/job/160568419668)|windows-2022|cancelled|—|—|—|
|[8a94dc417](https://github.com/hibi89/AXI/actions/runs/51933737687/job/160568419971)|ubuntu-24.04|success|376|48|121.68|
|[2f500b609](https://github.com/hibi89/AXI/actions/runs/51934038655/job/160569361777)|windows-2022|cancelled|—|—|—|
|[2f500b609](https://github.com/hibi89/AXI/actions/runs/51934038655/job/160569362052)|ubuntu-24.04|success|378|49|173.091|
|[caa863ffd](https://github.com/hibi89/AXI/actions/runs/51934274195/job/160570132619)|ubuntu-24.04|success|378|49|182.888|
|[caa863ffd](https://github.com/hibi89/AXI/actions/runs/51934274195/job/160570132898)|windows-2022|success|426|1|563.523|
|[7ffd0bfc6](https://github.com/hibi89/AXI/actions/runs/51934682003/job/160571441944)|ubuntu-24.04|success|381|50|176.454|
|[7ffd0bfc6](https://github.com/hibi89/AXI/actions/runs/51934682003/job/160571441963)|windows-2022|success|430|1|381.485|

GPU 항목을 작업공간 메뉴 처음에 추가하면서 번호 기반 검사가 다른 동작을 실행했다. 초기 Windows 실행에서 사본 복원 검사가 실패했고 승인 대조 검사가 백업 복사 대화상자를 열어 작업 제한에 걸렸다. 이전 시험 ZIP 34c727b와 8a94dc4는 이 메뉴 순서를 갖는다. 최종판은 기존 순서를 보존하고 GPU를 마지막에 둔다. UI 검사도 정해진 위치의 문구를 확인하고 이름으로 실행한다. 최종 Windows 실행에서 복원, AXNODE 승인 대조, 규칙 교육, GPU 점검을 다시 확인했다.

## 선택적 장치 점검

[계획](../../docs/offline/gpu-probe-v1.md) · [진단 검사](../../tests/test_gpu_observation.py). 기본 doctor는 장치 조회를 하지 않는다. doctor --gpu 또는 작업공간 → GPU 메모리 점검에서만 시스템 경로의 도구를 호출한다.

|실행기|실제 조회|사유|
|---|---|---|
|ubuntu-24.04|UNMEASURED|tool_missing|
|windows-2022|UNMEASURED|tool_missing|

합성 출력으로 4096 MiB 전체, 사용 768 MiB, 여유 3072 MiB를 직접 대조했다. 여러 장치를 합산하지 않고 잘못된 출력 14종과 실행 오류 3종을 미측정으로 처리했다. Windows에서 중복 요청 거부, 오래된 응답 무시, 실패 뒤 수치 제거도 확인했다. 실제 GTX 1050 Ti, 모델 배치·열·지속 실행과 별도 검수는 확인하지 않았다.
