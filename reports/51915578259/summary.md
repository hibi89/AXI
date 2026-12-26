# S18·S19·S20 · 연구 자료와 판정 변화 대조

2026-12-26 16:34 KST · [사전 기준](../../docs/offline/research-compare-v1.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-37935a3.zip)

[소스](https://github.com/hibi89/AXI/actions/runs/51915374759) 37935a30fbdb54e4494d32183819710223eacef6 · [ZIP 검증](https://github.com/hibi89/AXI/actions/runs/51915578259) 51b8c9645194879c4334010de35943e1b8166efd

windows-2022 352건 통과·1건 생략, ubuntu-24.04 319건 통과·34건 생략. ZIP SHA-256은 76f94a63d410083d776835173d103efd3f9f5d916e6b352b9765252eaf2e972e이다. 기존 348개 시험을 유지하고 5개를 추가했다.

|사례|판정 전후|판정 변화|수정 필드|추가|삭제|적용 상태 변화|
|---|---|---|---|---:|---:|---:|
|order|REVIEW_CHANGE → REVIEW_CHANGE|없음|없음|0|0|0|
|same_url|REVIEW_CHANGE → REVIEW_CHANGE|없음|없음|0|0|0|
|excluded|REVIEW_CHANGE → REVIEW_CHANGE|없음|source_version, value|0|0|0|
|dispute|REVIEW_CHANGE → HOLD|있음|value|0|0|0|
|resolved|HOLD → KEEP|있음|value, value|0|0|0|
|candidate|REVIEW_CHANGE → REVIEW_CHANGE|있음|value|0|0|0|
|replace|REVIEW_CHANGE → REVIEW_CHANGE|없음|없음|1|1|0|
|query|REVIEW_CHANGE → REVIEW_CHANGE|없음|없음|1|1|0|
|version|REVIEW_CHANGE → REVIEW_CHANGE|있음|source_version, value|0|0|0|
|scope|REVIEW_CHANGE → HOLD|있음|environment|0|0|1|

## 무엇을 비교했나

[사례 코드](../../tests/test_research_comparison.py)에서 동일한 주제, 환경, 대상 버전과 현행 값으로 두 연구를 접수한 뒤 원본을 대조했다. 판정 종류, 제안 값, 보류 이유 중 하나라도 바뀌면 판정 변경으로 표시한다. 두 결과를 표시할 때 기준일, 적용 자료, 제외 사유와 실행 번호를 함께 제공한다. 표에서 REVIEW_CHANGE는 변경 검토, KEEP은 현행 유지, HOLD는 판단 보류다.

후보 값만 16에서 24로 바뀐 경우에는 두 실행 모두 변경 검토였으나 제안 값이 달라졌다. 반대로 적용 대상이 아닌 자료의 버전과 값이 바뀌어도 판정은 같았다. 순서만 바뀐 자료와 같은 주소의 위치 표시 변경을 수정으로 집계하지 않았다.

별도 시험에서 2027-01-01까지 유효한 자료를 다음 날 다시 평가했다. 원문 변경은 없고 적용 상태가 조건 일치에서 만료로 바뀌었다. 같은 실행, 관련 없는 과제, 기준일 역행, 주제·버전·환경·현행 값 불일치, 어느 한쪽의 과제 확인값 또는 출력 파일 손상은 거절했다.

## 결함과 수정

[첫 시험](https://github.com/hibi89/AXI/actions/runs/51915123968)에서 손상된 원장을 모사한 메모리 데이터베이스 연결에 두 번째 읽기 트랜잭션을 시작해 OperationalError가 발생했다. 기존 구현은 실제 작업공간에서는 별도 연결 두 개로 조회해 같은 시점의 원장임을 보장하지 못했다. 재검토 함수와 비교 함수가 같은 계산 절차를 사용하고, 비교하는 두 실행은 하나의 읽기 트랜잭션에서 조회하도록 고쳤다. 파일은 각각 읽어 재계산 결과와 대조한다. 파일 시스템 전체에 대한 원자적 스냅샷을 보장하지 않는다.

## 압축본과 작업대

이전 2edc239 패키지에서 만든 연구와 새 버전에서 만든 두 연구를 새 작업공간에서 비교했다. [압축본 시험](../../tests/test_compare_archive.py)은 운영체제별로 소켓 및 하위 프로그램 실행을 막은 CLI 프로세스 17개를 사용했다. 만료로 보류했다가 새 자료로 현행 유지가 된 경우, 기준일 역행, 바뀐 출력 파일을 두 방향에서 거절하는 경우를 확인했다. 세 작업의 보고서는 시험 전후 동일했다. Windows 작업대에서는 비교 기준을 지정한 뒤 만료를 확인하고 첫 파일이 사라지면 이전 비교가 화면에 남지 않는지 확인했다.

    python -I -m unittest discover -s tests -p test_research_comparison.py -v
    python -I -m unittest discover -s tests -p test_compare_archive.py -v

자료는 공개 합성 사례이며 실제 모델과 외부 출처는 사용하지 않았다. 관측한 변경 내역만으로 성능 향상이나 인과 관계를 추정하지 않는다.
