# WIN · 작업대·패키지·PC 인수

[전체 작업표](README.md) · [현재 위치와 이력](LOG.md) · [환경·완료 규칙](README.md#rules) · [원래 단계표](../IMPLEMENTATION_PLAN.md)

깨끗한 환경에서 실행·제거·복원을 증명하고 별도 검토와 소유자 인수를 기록한다.

6개 묶음 · 32개 세부 작업 · 초기 추정 40~80시간. ID는 고정한다. 확인한 증거가 있을 때만 표시한다.

|이동|작업|선행 묶음|환경|건수|
|---|---|---|---|---:|
|[WIN01](WIN.md#win01)|작업대 기본 흐름|[APP03](APP.md#app03)|Windows|5|
|[WIN02](WIN.md#win02)|작업 제어와 내보내기|[WIN01](WIN.md#win01) · [APP09](APP.md#app09)|Windows+격리|6|
|[WIN03](WIN.md#win03)|설치와 진단 후보|[BASE07](BASE.md#base07) · [WIN01](WIN.md#win01)|Windows|6|
|[WIN04](WIN.md#win04)|검증 후보 동결|[WIN02](WIN.md#win02) · [WIN03](WIN.md#win03) · [NODE07](NODE.md#node07) · [MODEL05](MODEL.md#model05) · [EVAL08](EVAL.md#eval08)|기본|5|
|[WIN05](WIN.md#win05)|기술 인수 G1~G3·G6|[WIN04](WIN.md#win04) · [NODE02](NODE.md#node02)|Windows+독립|4|
|[WIN06](WIN.md#win06)|G7 독립 검토와 소유자 인수|[WIN05](WIN.md#win05) · [GPU05](GPU.md#gpu05) · [EVAL17](EVAL.md#eval17) · [MOVE03](MOVE.md#move03)|독립|6|

## WIN01

**작업대 기본 흐름** · S19 · Windows

선행 [APP03](APP.md#app03)  
검토 위치 [ui.py](../../src/axi/ui.py) · [test_desk.py](../../tests/test_desk.py) · [test_review_ui.py](../../tests/test_review_ui.py)  
남길 증거 — 클릭·키보드 경로와 화면 기록

- [ ] `WIN01-01` 작업 큐·모델 준비·실측 자원·보류 이유를 처음 화면에서 구분한다.
- [ ] `WIN01-02` 문장 입력과 명세 파일 열기가 같은 요청 미리보기로 가는지 확인한다.
- [ ] `WIN01-03` 백엔드 별칭 검색에서 버전·실패·적용 범위·예상 비용을 확인할 수 있게 한다.
- [ ] `WIN01-04` 같은 이름의 노드를 바꿔 선택한다. 앞선 선택의 승인 버튼이 남지 않아야 한다.
- [ ] `WIN01-05` 긴 한글과 화면 확대에서 키보드 이동 순서와 버튼 가림을 검사한다.

## WIN02

**작업 제어와 내보내기** · S19 · Windows+격리

선행 [WIN01](WIN.md#win01) · [APP09](APP.md#app09)  
검토 위치 [ui.py](../../src/axi/ui.py) · [test_activity.py](../../tests/test_activity.py) · [test_queue.py](../../tests/test_queue.py)  
남길 증거 — G6 후보 사용자 시연

- [ ] `WIN02-01` 실행·대기·일시정지·재개·취소를 각각 클릭과 키보드로 확인한다.
- [ ] `WIN02-02` 긴 작업 중 화면이 응답하는지 측정한다. 창을 닫고 다시 열어 상태를 원장과 비교한다.
- [ ] `WIN02-03` 요구별 수정 내용·실패 시험·영향 파일·복원 지점을 한 흐름에서 검토한다.
- [ ] `WIN02-04` 반영 승인과 경험 승격을 분리한다. 한쪽 취소가 다른 권한을 남기지 않아야 한다.
- [ ] `WIN02-05` 결과·시험 근거·사용 버전을 내보내고 새 폴더에서 다시 연다. 누락된 자료는 이름과 사유를 표시한다.
- [ ] `WIN02-06` 진단 자료에서 개인 경로·원문·비밀 표식이 빠졌는지 확인한다. 원래 프로젝트는 변경하지 않는다.

## WIN03

**설치와 진단 후보** · S01 S19 S20 · Windows

선행 [BASE07](BASE.md#base07) · [WIN01](WIN.md#win01)  
검토 위치 [build.py](../../packaging/build.py) · [OFFLINE.md](../../packaging/OFFLINE.md) · [test_portable_archive.py](../../tests/test_portable_archive.py)  
남길 증거 — Windows 설치·업그레이드·제거 안내

- [ ] `WIN03-01` 설치 필수와 선택 의존성을 구분한다. Python·Tk·PowerShell과 모델의 필요 시점을 적는다.
- [ ] `WIN03-02` 모델 없는 기본 경로를 빈 환경에서 확인한다. WSL·Docker·VM 없이 실행 가능한 기능을 명시한다.
- [ ] `WIN03-03` 단일 진단 진입점에서 설치·기본 예제·자원·미측정 사유를 비파괴로 수집한다.
- [ ] `WIN03-04` 이전 검증본 사본을 새 버전으로 전환하고 원장과 사용자 자료를 대조한다.
- [ ] `WIN03-05` 업그레이드가 실패하면 기존 앱과 기존 자료를 함께 복귀한다. 실패한 후보 자료는 분리한다.
- [ ] `WIN03-06` 설치본과 ZIP별 실행·복원·제거 절차를 처음부터 다시 따라간다. 지원하지 않은 조건은 표시한다.

## WIN04

**검증 후보 동결** · S16 S17 S18 S19 S20 · 기본

선행 [WIN02](WIN.md#win02) · [WIN03](WIN.md#win03) · [NODE07](NODE.md#node07) · [MODEL05](MODEL.md#model05) · [EVAL08](EVAL.md#eval08)  
검토 위치 [CLOUD_RUNBOOK.md](../../docs/CLOUD_RUNBOOK.md) · [ACCEPTANCE_QUEUE.md](../../docs/ACCEPTANCE_QUEUE.md)  
남길 증거 — 후보 ID와 변경 금지 목록

- [ ] `WIN04-01` 기능·사용자 흐름·평가 경로가 들어간 소스와 설치본·ZIP·환경 설정 해시를 묶는다.
- [ ] `WIN04-02` S01~20 각각에 정상·실패·재시험·근거 경로를 연결한다. 누락은 빈칸 대신 사유를 남긴다.
- [ ] `WIN04-03` 최종 후보로 전체 단위·정적·타입·설치·압축본 검사를 반복한다. 이전 후보에서 가져온 결과는 별도 행이다.
- [ ] `WIN04-04` 패키지 포함 목록·모델 제외·라이선스·설치 및 복귀 안내를 대조한다.
- [ ] `WIN04-05` 수정 시 새 후보 ID를 부여하고 G1~G7 중 재검사가 필요한 범위를 표시한다. 기존 실패 이력은 보존한다.

## WIN05

**기술 인수 G1~G3·G6** · S12 S14 S19 S20 · Windows+독립

선행 [WIN04](WIN.md#win04) · [NODE02](NODE.md#node02)  
검토 위치 [ACCEPTANCE_QUEUE.md](../../docs/ACCEPTANCE_QUEUE.md) · [AXNODE_CONTRACT.md](../../docs/AXNODE_CONTRACT.md)  
남길 증거 — 동일 후보의 게이트별 판정표

- [ ] `WIN05-01` G1에서 빌드·단위·타입·정적 검사 및 소스·설치·ZIP 결과를 대조한다. 필수 생략은 통과시키지 않는다.
- [ ] `WIN05-02` G2에서 손상·경합·중단·승인 철회와 복원 시험을 재현한다. 유실·중복·권한 밖 변경은 0건이어야 한다.
- [ ] `WIN05-03` G3에서 독립 원형 표본과 동적 가지·합류·부분 복구를 같은 후보에서 확인한다.
- [ ] `WIN05-04` G6에서 처음 쓰는 평가자가 요청부터 결과 재열기·취소·복귀까지 직접 수행한다. 막힌 단계와 도움 횟수를 기록한다.

## WIN06

**G7 독립 검토와 소유자 인수** · S17 S18 S19 S20 · 독립

선행 [WIN05](WIN.md#win05) · [GPU05](GPU.md#gpu05) · [EVAL17](EVAL.md#eval17) · [MOVE03](MOVE.md#move03)  
검토 위치 [ACCEPTANCE_QUEUE.md](../../docs/ACCEPTANCE_QUEUE.md) · [EXPERIMENT_PROTOCOL.md](../../docs/EXPERIMENT_PROTOCOL.md)  
남길 증거 — 별도 기술·연구 검토와 최종 판단

- [ ] `WIN06-01` G4의 모든 시험군과 채점 근거를 대조한다. C 미실행과 보류된 성능 주장을 명시한다.
- [ ] `WIN06-02` 별도 기술 검토자가 고정 소스·ZIP에서 설치·장애·복구를 재현한다. 자체 검사와 별도 기록한다.
- [ ] `WIN06-03` 별도 연구 검토자가 자료 누출·실패 분모·재사용 비용·분할 해시·점수 차이를 독립 계산한다.
- [ ] `WIN06-04` 각 지적에 수정 ID와 최초 실패·재시험을 연결한다. 후보가 바뀌면 관련 게이트를 다시 연다.
- [ ] `WIN06-05` G1~G7과 PC 단절 조건을 한 표로 제출한다. 미통과 항목이 있으면 최종 인수를 보류한다.
- [ ] `WIN06-06` 모든 필수 증거가 갖춰졌을 때 소유자의 수락·반려·조건을 기록한다. 배포와 main 병합은 별도 결정이다.

[진행 기록 갱신](LOG.md) · [전체 작업표로 돌아가기](README.md)
