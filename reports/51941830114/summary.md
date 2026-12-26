# 한영 경험 검색과 버전 선택

2026-12-26 20:44 KST · [검증 ZIP](../../packaging/AXI-181474f.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 9977445dc6a4d5c35fc1e669371b297a53fe1445d8d8435d1acc4cac1d378240. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[181474fb6](https://github.com/hibi89/AXI/actions/runs/51941404011/job/160592589922)|windows-2022|451|1|452.171|
|[181474fb6](https://github.com/hibi89/AXI/actions/runs/51941404011/job/160592590030)|ubuntu-24.04|395|57|122.941|
|[c1107d093](https://github.com/hibi89/AXI/actions/runs/51941830114/job/160593894032)|ubuntu-24.04|398|58|197.739|
|[c1107d093](https://github.com/hibi89/AXI/actions/runs/51941830114/job/160593894389)|windows-2022|455|1|537.877|

[사전 조건](../../docs/EXPERIENCE_LOOKUP_V1.md) · [비교 작업](https://github.com/hibi89/AXI/actions/runs/51941404105) · [비교 구현](../../ci/discovery.py) · [소스와 ZIP 검사](../../tests/test_experience_lookup.py)

백엔드 정산 두 버전과 변환 규칙 두 개를 같은 방식으로 등록했다. 지정한 검색어별로 예상한 모든 버전이 있고 잘못 포함된 버전은 없어야 정답이다. Windows 2022와 Ubuntu 24.04의 행을 대조했다.

|검색어|예상|기존 ZIP|수정본|
|---|---|---|---|
|settlement.receipt|S1, S2|S1, S2|S1, S2|
|백엔드.axnode|S1, S2|S1, S2|S1, S2|
|backend|S1, S2, amounts, prices|없음|S1, S2, amounts, prices|
|정산|S1, S2|없음|S1, S2|
|settlement|S1, S2|S1, S2|S1, S2|
|transform|amounts, prices|amounts, prices|amounts, prices|
|상한|prices|없음|prices|
|ceiling|prices|없음|prices|
|prices|prices|없음|prices|
|amounts|amounts|없음|amounts|
|백엔드 상한|prices|없음|prices|
|backend amounts|amounts|없음|amounts|
|백엔드 정산|S1, S2|없음|S1, S2|
|정산 승격|S1|없음|S1|
|상한 초안|prices|없음|prices|
|미등록단어|없음|없음|없음|
|pricesx|없음|없음|없음|

S1은 승격된 정산 버전, S2는 정산 초안이다. prices와 amounts는 각 입력 이름으로 구분한 변환 초안이다. 기존 ZIP은 6/17, 수정본은 17/17이고 두 방식 모두 잘못 포함된 버전은 없었다. 후보가 여러 개면 작업대에서 행을 직접 선택할 때까지 버전 동작을 잠근다. CLI에서 후보 없음, 단일, 복수의 상태와 원문을 생략한 목록을 확인했다. 검색 전후 명세·영수증·버전·승인 이력이 같은지 비교했다.

고정된 메타데이터 검색 시험이다. 임의의 자연어 질의, 사용자 별칭 편집, 새 과제에서의 적합성은 별도다.
