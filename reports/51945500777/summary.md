# 합계 구간과 상한을 명시해 25개 규칙 재교육

2026-12-26 21:17 KST · [검증 ZIP](../../packaging/AXI-0cb76c4.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 d83c00bd5b06e602baea0cd723b038d60e430af134094682327473738d403c71. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[0cb76c45e](https://github.com/hibi89/AXI/actions/runs/51945086914/job/160604125308)|windows-2022|472|1|443.896|
|[0cb76c45e](https://github.com/hibi89/AXI/actions/runs/51945086914/job/160604125587)|ubuntu-24.04|408|65|169.555|
|[847cec176](https://github.com/hibi89/AXI/actions/runs/51945500777/job/160605425981)|windows-2022|475|1|507.535|
|[847cec176](https://github.com/hibi89/AXI/actions/runs/51945500777/job/160605426267)|ubuntu-24.04|410|66|129.586|

[시험 계획](../../docs/DISCOUNT_BAND_V1.md) · [시행 코드](../../ci/band.py) · [25개 과제별 모델 없는 실행](https://github.com/hibi89/AXI/actions/runs/51945511305) · [회귀 검사](../../tests/test_discount_band.py)

[이전 연구](../51944221382/summary.md)의 동일한 25개 문제다. 57aa5a7c591a78d8ca69dbcac8ac17623cfd4026에서 python -I -B ci/band.py로 비교했다. 각 운영체제에서 처음 가르친 식 25개가 추가 검증에서 모두 격리됐다. 오답 사례를 명시적으로 고정한 다음, 3개 훈련 예시에 한 개를 추가하고 다음 정보를 제공했다.

|제공한 조건|업무 수|훈련 예시 / 검증 사례|별도 승인 후 새 입력 정답|
|---|---:|---:|---:|
|결과 상한|13|4 / 5|65 / 65|
|목록 합계의 구간 양끝과 차감액|12|4 / 5|60 / 60|

두 OS의 과제별 입력과 결과가 일치해 한 벌을 저장했다. 같은 업무의 서로 다른 입력에서 L2로 실행했고 모델 호출은 없었다. 구간 안팎 네 경계의 검증 누락, 잘못된 범위, 조건 변경 뒤 승인, Windows 입력 도중 변경과 철회를 검사했다. 새 구간은 자동 수정으로 변경하지 않는다.

사람이 부족한 규칙을 알려 주고 경계 근처 사례를 추가한 뒤에 얻은 결과다. 임의 구간을 발견하거나 독립 표본에서 일반화한 결과로 볼 수 없다.
