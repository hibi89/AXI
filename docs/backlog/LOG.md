# AXI · 중단 지점과 재개 기록

**[DEMO-A MVP](../../MVP.md) · 다음 개발 시 [APP03-05](APP.md#app03)** · [전체 작업표](README.md) · [첫 통합 시험](../FIRST_MISSION.md) · [코드 인계](../../HANDOFF.md)

## 현재 위치

- **2027-01-01 KST · [AX ZERO 설계 2판](../AX_ZERO_OPTIMIZATION.md)** · 추가 학습으로 회수할 시간과 탐색·검증 비용을 비교해 간격과 중지·재개를 결정한다. ZERO05-06f~h는 구현·검증 전이다. 기존 P123과 SPEED-01 R001 순서 유지.

- **2027-01-01 KST · [AX ZERO 연산 최적화 설계](../AX_ZERO_OPTIMIZATION.md)** — 병목 관찰, 후보 조합, 별도 검증, 허용된 설정 자동 선택과 복귀를 ZERO05-06a~e에 연결했다. 설계 단계이며 실행기는 미구현이다. 제품 P123, 속도 SPEED-01 R001 순서는 유지한다.

- **2027-01-01 KST · 필수 설계 반영 · 대기 유지**　[병렬 재검증과 부분 재계산](../PARALLEL_RECHECK.md)을 APP03-05~06과 NODE05에서 확인한다. 피카소 제안 #1을 반영했다. 다음 개발은 기존 P123이며, 이 기능의 첫 검사는 NODE05-01a다. 구현·성능 시험은 아직 하지 않았다.

- 2026-12-30 20:52 KST · NEW-02/03 중간 저장 · 대기 · [P107~122](../AXI_FIRST_SOLUTION_LAB.md) · 다음 P123 APP07~08 합성 A/B 수정 전후 비교. BASE06·APP04 확인, APP03-05~06 미완료. 임시 워크플로 제거.

- [완성 계획과 첫 20~40시간](../AXI_COMPLETION_PLAN.md) · NEW-01부터 시작해 NEW-03에서 APP03-05를 함께 검증한다. 최신 중단 지점은 위 P107~122 기록을 따른다.

- 2026-12-30 19:53 KST · [방법 비교](../AXI_METHOD_DECISION.md)와 [오프라인 연구 검토기](../AXI_PORTABLE_REVIEW.md)를 보존했다. 연구 다음 항목은 DEMO-A/NEW-01이다. 개발용 예시가 없는 새 업무의 첫 해결에 초점을 둔다. 기존 APP03-05의 제품 통합과 실제 승인 경계 검증은 남아 있다.

## 이전 중단 지점

- 현재 범위는 [MVP 실행과 복구](../../reports/52701717516/summary.md)까지다. 개발을 다시 요청받으면 작업대 미리보기와 실행 사이의 변경 감지를 우선한다.

## 이전 계획

- 2026-12-30 · DEMO-A에서 A의 수정·복구와 B의 정책 선택을 함께 연결한다. 이전의 APP03-03 단독 우선순위를 대체한다. 통합 실행 전이며 새 PASS는 없다.

## 이전 기준 기록

- 2026-12-30 · [AXI 독립 실행 기준](../ULTIMATE_BLUEPRINT.md)을 반영했다. 문서만 갱신했으며 작업 ID와 완료 표시는 유지한다. [다음 시험 입력과 판정](../../HANDOFF.md)을 확인한다.

- BASE01·APP01·APP02를 확인했다. [BASE04와 APP03-01~02](../../reports/52134748269/summary.md)를 확인했다. 다음은 APP03-03 동명 후보 선택 시험이다. [호출 경로와 계획 형식](../APP03_PREVIEW.md)을 먼저 읽는다. BASE02와 BASE05도 독립 진행 가능하다. [공개 비교](../../reports/52133118367/summary.md) · [프로젝트 A 선행 시험](../../reports/52133390698/summary.md)
- 기준 브랜치는 [dev/axi-v1](https://github.com/hibi89/IL-LABS-VonNeumann/tree/dev/axi-v1)이다. 분해 기준은 [10905d3](https://github.com/hibi89/IL-LABS-VonNeumann/commit/10905d3e53c83bcee8416923f7bd9478529a3b9e)이다. 재개 시 원격 HEAD를 새로 확인한다.
- 새 소스 후보 [5f50050](https://github.com/hibi89/IL-LABS-VonNeumann/commit/5f500501874591bd0e99d529da784ea12eb1177b)는 CI에서 임시 빌드했다. 아래 고정 ZIP에는 새 판정이 포함되지 않는다.
- 이전 ZIP의 실행 코드 [c2ad53a](https://github.com/hibi89/IL-LABS-VonNeumann/commit/c2ad53abd186beec8141d7f8c8aef42babdf5ae1) · [ZIP 추가 9a7c9d2](https://github.com/hibi89/IL-LABS-VonNeumann/commit/9a7c9d20c8f5d7488606e6896a01b35b2ebf089f) · [AXI-c2ad53a.zip](../../packaging/AXI-c2ad53a.zip)
- SHA-256 `8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25`
- [기존 회귀](../../reports/51955560403/summary.md)는 Windows 513건 통과·1건 생략, Ubuntu 437건 통과·77건 생략이다. [60분 복구 64주기](../../reports/51951347549/endurance.md)는 AXI-ebd2a12.zip 기록이다. 두 버전의 성과를 합치지 않는다.
- 이번 체크 목록은 향후 확인할 범위다. 기존 성과는 [실험 기록](../EXPERIMENT_INDEX.md)에 그대로 남아 있다.

## 첫 세션의 조사 기준

먼저 [지침](../../AGENTS.md)과 [클라우드 절차](../CLOUD_RUNBOOK.md)를 읽고 현재 후보의 증거를 분리한다. 아래는 조사 출발점이다. 재실행 전에 원격 버전과 대조한다.

|검사|대상 예시|분류할 내용|
|---|---|---|
|[실행 범위](../../tests/test_execution_scope.py)|AXI-c2ad53a.zip|소스 시험과 지정 ZIP 시험을 별도 행으로 유지|
|[사전 대조](../../tests/test_spec_assessment.py)|AXI-0ec1800.zip|이전 고정본을 보존하고 현 후보의 동일 검사 유무 확인|
|[업그레이드](../../tests/test_upgrade.py)|여러 버전 쌍|이전·이후 해시를 함께 기록하고 최신 후보로의 이전을 분리|
|[복구 사슬](../../ci/recovery_chain.py)|AXI-ebd2a12.zip|다음 후보의 단기 대조부터 통과한 뒤 장기 검사|

보고서의 각 행에는 후보 소스, 패키지 SHA-256, 시험 이름, 실행 대상, OS·런타임, 실행 ID·링크, 결과, 생략 사유를 둔다. 기존 결과를 확인할 수 있으면 같은 시험을 불필요하게 다시 시작하지 않는다.

## 중단 직전에 갱신할 것

1. 진행 중인 ID와 마지막으로 확인한 작업, 남은 실패·미실행, **다음 한 건**을 위에 갱신한다. 미완료 실행의 번호를 유지한다.
2. 해당 분야 파일에서 근거가 연결된 항목만 체크한다. 발견한 결함은 입력·기대값·실제값·재시험을 연결한다.
3. 아래 표에 한 줄을 추가한다. 공개 가능한 합성 결과만 reports/ 아래에 남기고, 상세 기록은 [STATUS](../../STATUS.md)와 [HANDOFF](../../HANDOFF.md)에 연결한다.
4. 실제 작업시간과 장비 대기를 구분한다. 원격 커밋과 파일 내용을 읽어 변경이 보존됐는지 확인한다.

|KST|ID|작업 상태 / 판정|소스·실행·근거|미해결 / 재개 조건|다음 ID|작업시간|
|---|---|---|---|---|---|---|
|2026-12-26|계획|정리 완료 / 구현 미착수|[분해 기준](../ULTIMATE_BLUEPRINT.md) · [첫 시험](../FIRST_MISSION.md)|R4 후보별 증거 분리|BASE01-01|미집계|
|2026-12-28|BASE01·APP01~02|완료 / 공개 대조 PASS|[48건씩](../../reports/52133118367/summary.md) · [수정·복귀](../../reports/52133390698/summary.md)|반대 키 오류 분류와 실제 편집기 연동 필요|BASE04-01|미집계|
|2026-12-28|BASE04·APP03-01~02|[회귀 근거](../../reports/52134748269/summary.md)|5f50050|공통 미리보기 연결·지정 파일과 자동 경로 구분 유지|APP03-03|미집계|
|2026-12-30|DEMO-A · APP03-03~04|합성 MVP PASS|[de4d81d](../../reports/52701717516/summary.md)|작업대 실행 고정과 재개·실모델 미검증|APP03-05|경과 시간과 실작업 구분 전|

작업 상태는 대기·진행·완료·보류로, 시험 판정은 PASS·FAIL·HOLD·NOT_RUN으로 구분한다. 자료나 환경 때문에 보류하면 그 조건이 해소된 뒤 시작할 정확한 ID를 남긴다. 현재 작업표의 체크 상태와 이력에 차이가 있으면 실제 증거부터 다시 확인한다.
