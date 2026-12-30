# BASE · 기준본과 복구

[전체 작업표](README.md) · [현재 위치와 이력](LOG.md) · [환경·완료 규칙](README.md#rules) · [원래 단계표](../IMPLEMENTATION_PLAN.md)

현재 후보에서 실제로 확인된 범위를 고정하고 회귀 실패를 재현한다.

7개 묶음 · 38개 세부 작업 · 초기 추정 20~40시간. ID는 고정한다. 확인한 증거가 있을 때만 표시한다.

|이동|작업|선행 묶음|환경|건수|
|---|---|---|---|---:|
|[BASE01](BASE.md#base01)|기준본과 기존 증거 분리|시작|기본|6|
|[BASE02](BASE.md#base02)|동일 후보 재현|[BASE01](BASE.md#base01)|기본|5|
|[BASE03](BASE.md#base03)|Windows 설치와 제거|[BASE02](BASE.md#base02)|Windows|5|
|[BASE04](BASE.md#base04)|입력 계약과 승인|[BASE01](BASE.md#base01)|기본|5|
|[BASE05](BASE.md#base05)|원장·이전·경합|[BASE01](BASE.md#base01)|기본|6|
|[BASE06](BASE.md#base06)|쓰기 경계와 격리|[BASE04](BASE.md#base04)|기본|5|
|[BASE07](BASE.md#base07)|Windows 복구와 후보 동결|[BASE03](BASE.md#base03) · [BASE04](BASE.md#base04) · [BASE05](BASE.md#base05) · [BASE06](BASE.md#base06)|Windows|6|

[고정 ZIP 대조와 근거](../../reports/52133118367/summary.md) · [프로젝트 A 선행 시험](../../reports/52133390698/summary.md)

## BASE01

**기준본과 기존 증거 분리** · S01 S03 · 기본

선행 없음  
검토 위치 [RESUME.md](../../docs/RESUME.md) · [results.json](../../reports/51955560403/results.json) · [test_execution_scope.py](../../tests/test_execution_scope.py) · [test_upgrade.py](../../tests/test_upgrade.py)  
남길 증거 — 후보별 시험 목록과 미확인 사유

- [x] `BASE01-01` 원격 dev/axi-v1 HEAD와 10905d3 이후 차이를 확인해 코드·패키지·문서 변경을 구분한다. 진행 중인 실행은 번호를 보존한다.
- [x] `BASE01-02` 후보 소스 c2ad53a와 ZIP 추가 커밋 9a7c9d2의 관계를 확인한다. 새 소스가 있으면 별도 후보 행을 만든다.
- [x] `BASE01-03` AXI-c2ad53a.zip의 SHA-256을 보고서와 대조한다. 다른 바이트이면 설치하지 않고 출처부터 조사한다.
- [x] `BASE01-04` tests와 ci에서 ZIP 이름·해시·소스 빌드 참조를 수집한다. 고정본, 동적 빌드, 소스 전용으로 나눈다.
- [x] `BASE01-05` 기존 양쪽 OS 결과를 시험 이름으로 대조한다. Windows 513+1, Ubuntu 437+77은 이전 관측값으로 보존한다.
- [x] `BASE01-06` 각 생략에 OS·화면·권한·도구 등 실제 사유를 붙인다. 대응 환경에서도 한 번도 실행되지 않은 항목을 뽑는다.

## BASE02

**동일 후보 재현** · S01 · 기본

선행 [BASE01](BASE.md#base01)  
검토 위치 [build.py](../../packaging/build.py) · [test_bundle.py](../../tests/test_bundle.py) · [test_strict_bundle.py](../../tests/test_strict_bundle.py)  
남길 증거 — 소스·ZIP·설치본 비교표

- [ ] `BASE02-01` 깨끗한 Python 3.11 환경 두 곳에서 런타임·SQLite·의존성·인코딩을 수집한다. 개인 경로는 제거한다.
- [ ] `BASE02-02` 동일 소스에서 ZIP을 두 번 빌드한다. 전체 바이트가 다르면 파일 순서·내용·시각 차이를 분리한다.
- [ ] `BASE02-03` 패키지 목록에서 개인 데이터·로컬 설정·모델·빌드 캐시를 제외했는지 확인한다. 누락된 필수 파일도 대조한다.
- [ ] `BASE02-04` 과거 ZIP 고정 시험은 유지하고 동일 후보를 주입할 별도 시험 목록을 만든다. 후보가 다르면 해당 행을 실패시킨다.
- [ ] `BASE02-05` 정적 검사와 타입 검사를 각각 실행하거나 미실행 사유를 남긴다. 도구·규칙·버전·검사 범위를 고정한다.

## BASE03

**Windows 설치와 제거** · S01 S20 · Windows

선행 [BASE02](BASE.md#base02)  
검토 위치 [OFFLINE.md](../../packaging/OFFLINE.md) · [test_install_pocket.py](../../tests/test_install_pocket.py) · [test_bundle.py](../../tests/test_bundle.py)  
남길 증거 — 빈 폴더 설치·제거 로그

- [ ] `BASE03-01` 공백과 한글이 섞인 빈 경로에 풀어 doctor와 작업대 시작을 확인한다.
- [ ] `BASE03-02` 다른 빈 계정용 경로에서 사용자 단위 설치를 시험한다. 기존 실행본을 덮어쓰지 않는다.
- [ ] `BASE03-03` Python 또는 Tk가 없는 조건을 각각 재현한다. 필요한 준비와 사용 가능한 경로가 구분돼야 한다.
- [ ] `BASE03-04` 설치를 중간에 취소한다. 미완성 폴더가 유효한 설치본으로 남지 않아야 한다.
- [ ] `BASE03-05` 제거 전후 사용자 자료와 이전 버전의 해시를 대조한다. 설치 도구가 만든 파일만 제거한다.

## BASE04

[신규 지정 파일 판정 근거](../../reports/52134748269/summary.md) · [호출 경로와 계획 v1](../APP03_PREVIEW.md)

**입력 계약과 승인** · S02 · 기본

선행 [BASE01](BASE.md#base01)  
검토 위치 [task.py](../../src/axi/task.py) · [test_submission_integrity.py](../../tests/test_submission_integrity.py) · [test_spec_assessment.py](../../tests/test_spec_assessment.py)  
남길 증거 — 입력별 허용·거부와 생성 파일 수

- [x] `BASE04-01` 정상 명세의 저장·재로딩 후 요구 ID와 입력 해시가 유지되는지 확인한다.
- [x] `BASE04-02` 미지 필수 속성·중복 ID·잘못된 가중치를 하나씩 넣어 거부 원인을 구분한다.
- [x] `BASE04-03` 허용 경로 밖 출력과 쓰기 승인 누락을 분리해 새 결과 파일 0개를 확인한다.
- [x] `BASE04-04` 접수 뒤 원본 입력이나 영수증 하나만 바꾼다. 변경된 작업은 시작되지 않아야 한다.
- [x] `BASE04-05` 출력 경로·환경만 바뀐 9가지 기존 조건을 후보에서 대조한다. 정산 재계산과 이전 값 재사용을 구별한다.

## BASE05

**원장·이전·경합** · S03 · 기본

선행 [BASE01](BASE.md#base01)  
검토 위치 [storage.py](../../src/axi/storage.py) · [test_authority.py](../../tests/test_authority.py) · [test_retry_held.py](../../tests/test_retry_held.py) · [test_snapshot_copy.py](../../tests/test_snapshot_copy.py)  
남길 증거 — 전후 원장 수·해시·미완료 상태

- [ ] `BASE05-01` 이전 스키마의 합성 원장 사본을 준비한다. 변환 전 작업·객체·승인 목록을 고정한다.
- [ ] `BASE05-02` 사본을 두 번 열어 이전이 반복돼도 행 수와 해시가 유지되는지 확인한다.
- [ ] `BASE05-03` 이전 도중 쓰기를 끊고 재개한다. 원본 변경과 사라진 작업을 집계한다.
- [ ] `BASE05-04` 동시 조회와 쓰기를 겹친다. 확정 전의 부분 영수증이 노출되지 않아야 한다.
- [ ] `BASE05-05` 동일 승인 재접수 8회를 스레드와 별도 프로세스로 각각 실행한다. 생성 1·기존 7·자식 ID 1개를 요구한다.
- [ ] `BASE05-06` 스냅샷을 복사하는 도중 자료를 바꾼다. 완성된 사본으로 등록되지 않아야 한다.

## BASE06

**쓰기 경계와 격리** · S04 · 기본

선행 [BASE04](BASE.md#base04)  
검토 위치 [storage.py](../../src/axi/storage.py) · [test_ledger_boundary.py](../../tests/test_ledger_boundary.py) · [test_control.py](../../tests/test_control.py)  
남길 증거 — 허용 작업 정상 대조와 범위 밖 변경 0건

- [x] `BASE06-01` 실행 전 작업 폴더 안팎에 합성 기준 파일을 만들고 목록·내용을 고정한다.
- [x] `BASE06-02` 승인한 객체 쓰기 한 건을 성공시킨다. 결과 파일과 원장 해시가 같아야 한다.
- [x] `BASE06-03` 절대 경로·상위 경로·링크·대상 교체를 각각 거부하는지 별도 임시 폴더에서 검사한다.
- [x] `BASE06-04` 목록에 없는 도구 호출과 자료 안의 지시문이 실행 권한을 얻지 못함을 확인한다.
- [x] `BASE06-05` 용량 부족과 취소를 각각 주입한다. 미완료 산출물의 성공 등록과 원본 변경은 모두 0건이어야 한다.

[BASE06 · Windows와 Linux 임시 폴더 검사](../../reports/52743893657/summary.md)

## BASE07

**Windows 복구와 후보 동결** · S01 S02 S03 S04 · Windows

선행 [BASE03](BASE.md#base03) · [BASE04](BASE.md#base04) · [BASE05](BASE.md#base05) · [BASE06](BASE.md#base06)  
검토 위치 [recovery_chain.py](../../ci/recovery_chain.py) · [endurance.md](../../reports/51951347549/endurance.md) · [ARCHIVE_MOVE_V1.md](../../docs/ARCHIVE_MOVE_V1.md)  
남길 증거 — R4 증거표와 재현 명령

- [ ] `BASE07-01` 재분석 지점·잠긴 파일·대소문자 충돌을 합성 폴더에서 검사한다. 지원하지 않은 항목은 따로 남긴다.
- [ ] `BASE07-02` 기존 장기 시험의 고정 ZIP을 보존하고 새 후보 이름·해시를 받는 시험 사본을 준비한다.
- [ ] `BASE07-03` 결과 쓰기 전·직후·객체 저장 후·완료 커밋 전 네 지점의 단기 복구를 먼저 통과시킨다.
- [ ] `BASE07-04` 네 구간 각 16주기와 사본 복원 4회, 완료 영수증 각 1건과 최종 철회 경고 1건을 대조한다.
- [ ] `BASE07-05` 소스와 ZIP 각각에서 Windows·Ubuntu 전체 회귀를 실행한다. 과거 시험 이름 누락과 새 실패를 조사한다.
- [ ] `BASE07-06` S01~04 증거를 같은 후보에 연결하고 G1·G2 미충족 항목을 표시한다. 불일치 시 마지막 검증본을 유지한다.

[진행 기록 갱신](LOG.md) · [전체 작업표로 돌아가기](README.md)
