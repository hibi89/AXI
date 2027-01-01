# ZERO · AX ZERO 경험 학습

[전체 작업표](README.md) · [현재 위치와 이력](LOG.md) · [환경·완료 규칙](README.md#rules) · [원래 단계표](../IMPLEMENTATION_PLAN.md)

검증한 실행에서 절차를 추출하고 틀린 규칙이 되살아나지 않게 한다.

6개 묶음 · 32개 세부 작업 · 초기 추정 40~80시간. ID는 고정한다. 확인한 증거가 있을 때만 표시한다.

|이동|작업|선행 묶음|환경|건수|
|---|---|---|---|---:|
|[ZERO01](ZERO.md#zero01)|경험 수명과 승인 경계|[BASE04](BASE.md#base04) · [BASE05](BASE.md#base05)|기본|5|
|[ZERO02](ZERO.md#zero02)|검증된 절차 추출|[ZERO01](ZERO.md#zero01) · [APP02](APP.md#app02)|기본|5|
|[ZERO03](ZERO.md#zero03)|정답이 여러 가지인 예시|[ZERO02](ZERO.md#zero02)|기본|5|
|[ZERO04](ZERO.md#zero04)|반례의 누락과 재발|[ZERO03](ZERO.md#zero03)|기본|5|
|[ZERO05](ZERO.md#zero05)|잘못된 재사용 차단|[ZERO01](ZERO.md#zero01) · [APP03](APP.md#app03)|기본|6|
|[ZERO06](ZERO.md#zero06)|P07 · 프로젝트 절차 변환|[APP09](APP.md#app09) · [ZERO04](ZERO.md#zero04) · [ZERO05](ZERO.md#zero05)|격리|6|

## ZERO01

**경험 수명과 승인 경계** · S09 · 기본

선행 [BASE04](BASE.md#base04) · [BASE05](BASE.md#base05)  
검토 위치 [registry.py](../../src/axi/registry.py) · [test_lifecycle.py](../../tests/test_lifecycle.py) · [test_activation_change.py](../../tests/test_activation_change.py)  
남길 증거 — 버전별 상태와 전이 기록

- [ ] `ZERO01-01` 동명·다른 ID와 같은 ID·다른 버전의 검색 결과를 대조한다. 이전 본문이 유지돼야 한다.
- [ ] `ZERO01-02` 후보·검증·승격·격리·철회의 허용 전이를 표로 고정한다. 잘못된 전이는 원장을 바꾸지 않는다.
- [ ] `ZERO01-03` 동시 승격을 재현한다. 활성 포인터 한 개와 대응하는 이력만 확정한다.
- [ ] `ZERO01-04` 승격 갱신 도중 중단한다. 재개 뒤 포인터와 이력이 같은 버전을 가리켜야 한다.
- [ ] `ZERO01-05` 유효한 이전 버전 복귀와 철회한 이전 버전 복귀를 분리해 후자만 차단한다.

## ZERO02

**검증된 절차 추출** · S09 S10 · 기본

선행 [ZERO01](ZERO.md#zero01) · [APP02](APP.md#app02)  
검토 위치 [registry.py](../../src/axi/registry.py) · [transform.py](../../src/axi/transform.py) · [test_induction.py](../../tests/test_induction.py)  
남길 증거 — 원본 실행과 후보의 대응표

- [ ] `ZERO02-01` 완료 영수증과 결과 해시를 대조해 추출 가능한 실행만 선택한다.
- [ ] `ZERO02-02` 취소·충돌·실패·변경된 결과에서 후보가 자동 생성되지 않게 한다.
- [ ] `ZERO02-03` 상수와 변수, 적용 전제, 실패 조건, 읽고 쓴 범위를 구분해 기록한다.
- [ ] `ZERO02-04` 경로·사용자 이름·개인 원문을 본뜬 합성 표식을 넣어 내보낸 후보에서 잔존 여부를 대조한다.
- [ ] `ZERO02-05` 같은 성공을 다시 추출해 중복 후보를 식별한다. 자동으로 활성 버전을 바꾸지 않는다.

## ZERO03

**정답이 여러 가지인 예시** · S10 S11 · 기본

선행 [ZERO02](ZERO.md#zero02)  
검토 위치 [transform.py](../../src/axi/transform.py) · [test_lesson_checks.py](../../tests/test_lesson_checks.py) · [test_inferred_cap.py](../../tests/test_inferred_cap.py)  
남길 증거 — 질문별 후보 수와 제거 근거

- [ ] `ZERO03-01` 같은 훈련 예시에 맞는 서로 다른 규칙 두 개를 남긴다. 하나를 임의로 정답 처리하지 않는다.
- [ ] `ZERO03-02` 두 후보가 다른 답을 내는 입력을 제시한다. 입력 범위와 사용자에게 묻는 이유를 기록한다.
- [ ] `ZERO03-03` 상한 바로 전·같음·직후, 구간 양 끝과 바깥을 독립 예제로 확인한다.
- [ ] `ZERO03-04` 새 예제가 기존 답과 모순되면 승격을 중지한다. 사용자가 답을 수정한 이력은 유지한다.
- [ ] `ZERO03-05` 구별 질문을 만들지 못하면 유효 범위를 좁히거나 보류한다. 추측을 합격 근거로 쓰지 않는다.

## ZERO04

**반례의 누락과 재발** · S10 S11 S16 · 기본

선행 [ZERO03](ZERO.md#zero03)  
검토 위치 [test_rejected_lesson.py](../../tests/test_rejected_lesson.py) · [test_revalidate.py](../../tests/test_revalidate.py) · [summary.md](../../reports/51940508262/summary.md)  
남길 증거 — 반례별 격리·해제·재검증 결과

- [ ] `ZERO04-01` 고정하지 않은 대조군과 고정한 오답 25건을 같은 후보에서 재실행한다.
- [ ] `ZERO04-02` 고정 반례 하나를 누락한 사본에서 검증 성공과 활성화를 차단한다.
- [ ] `ZERO04-03` 원래의 잘못된 답을 다시 가르칠 때 남는 오류를 측정한다. 격리와 정답 복구를 분리한다.
- [ ] `ZERO04-04` 수정 후보에 고정 반례 전부와 새 입력을 적용한다. 기존 성공까지 깨지면 승격하지 않는다.
- [ ] `ZERO04-05` 검수기 버전을 바꾼 뒤 과거 승인과 점수를 그대로 쓸 수 없도록 영향 목록을 만든다.

## ZERO05

**잘못된 재사용 차단** · S11 · 기본

선행 [ZERO01](ZERO.md#zero01) · [APP03](APP.md#app03)  
검토 위치 [registry.py](../../src/axi/registry.py) · [transform.py](../../src/axi/transform.py) · [test_exact.py](../../tests/test_exact.py)  
남길 증거 — 후보별 선택·탈락·재실행 기록

- [ ] `ZERO05-01` 입력 구조·정책·출력·평가기·환경·만료일을 하나씩 바꾼다. 제외된 이유가 표시돼야 한다.
- [ ] `ZERO05-02` 승인 계산식의 L2 실행 후 결과만 확인한 동일 입력이 L0으로 전환됨을 확인한다.
- [ ] `ZERO05-03` 결과 승인만 철회하면 L2로 재계산하고 계산식까지 철회하면 그 버전을 사용하지 못하게 한다.
- [ ] `ZERO05-04` 입력 값만 바꿔 과거 결과를 쓰지 않고 허용된 절차만 다시 쓰는지 대조한다.
- [ ] `ZERO05-05` 허용한 쓰기 작업을 다시 요청한다. 캐시만으로 반영 성공을 기록하지 않는다.
- [ ] `ZERO05-06` 조회 비용이 직접 계산보다 큰 사례는 자동 선택에서 제외한 결과와 비교한다.

[ZERO05-06a~h · 연산 최적화와 학습 비용 검증표](../AX_ZERO_OPTIMIZATION.md)에서 관찰·탐색·비교·자동 선택·복귀와 학습 손익·탐색 중지·재개·예산 복구를 확인한다. 상위 항목의 완료 근거에 연결한다.

## ZERO06

**P07 · 프로젝트 절차 변환** · S10 S15 S16 · 격리

선행 [APP09](APP.md#app09) · [ZERO04](ZERO.md#zero04) · [ZERO05](ZERO.md#zero05)  
검토 위치 [FIRST_MISSION.md](../../docs/FIRST_MISSION.md) · [transform.py](../../src/axi/transform.py) · [test_induced_package.py](../../tests/test_induced_package.py)  
남길 증거 — 원본과 축약 후보의 차이 목록

- [ ] `ZERO06-01` A의 성공 기록에서 열 대응과 중복 정책을 분리한다. 다른 프로젝트에 필요한 입력 조건을 적는다.
- [ ] `ZERO06-02` 타입이 정해진 순수 단계로 축약한다. 지원하지 않는 작업은 외부 코드로 대체하지 않는다.
- [ ] `ZERO06-03` 전표 전용 변형을 의도적으로 넣어 D03 오답과 승격 거절을 확인한다.
- [ ] `ZERO06-04` 축약 전후 정상·경계·충돌·권한 부족 결과와 부수 효과를 각각 비교한다.
- [ ] `ZERO06-05` 후보 검토 화면에 실패 사례와 적용 범위를 표시한다. 검토자가 보류한 후보는 검색 가능해도 실행되지 않는다.
- [ ] `ZERO06-06` 승격한 버전의 출처·승인자 역할·이전 버전·복귀 근거를 연결한다. 실행 이력에 개인 원문이 없어야 한다.

[진행 기록 갱신](LOG.md) · [전체 작업표로 돌아가기](README.md)
