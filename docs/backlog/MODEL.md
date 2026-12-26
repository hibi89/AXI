# MODEL · 실제 로컬 모델

[전체 작업표](README.md) · [현재 위치와 이력](LOG.md) · [환경·완료 규칙](README.md#rules) · [원래 단계표](../IMPLEMENTATION_PLAN.md)

모델이 필요 없는 계산과 남은 판단을 분리하고 실제 생성 상태를 확인한다.

5개 묶음 · 25개 세부 작업 · 초기 추정 40~80시간. ID는 고정한다. 확인한 증거가 있을 때만 표시한다.

|이동|작업|선행 묶음|환경|건수|
|---|---|---|---|---:|
|[MODEL01](MODEL.md#model01)|모델 사용 계약|[BASE04](BASE.md#base04)|기본|5|
|[MODEL02](MODEL.md#model02)|연결 실패와 동시 요청|[MODEL01](MODEL.md#model01)|기본|5|
|[MODEL03](MODEL.md#model03)|실제 보유 모델 확인|[MODEL02](MODEL.md#model02)|모델|5|
|[MODEL04](MODEL.md#model04)|국소 판단과 새 계획|[APP05](APP.md#app05) · [MODEL02](MODEL.md#model02)|기본|5|
|[MODEL05](MODEL.md#model05)|실제 요청 한 건 완주|[MODEL03](MODEL.md#model03) · [MODEL04](MODEL.md#model04) · [APP09](APP.md#app09)|모델+격리|5|

## MODEL01

**모델 사용 계약** · S05 · 기본

선행 [BASE04](BASE.md#base04)  
검토 위치 [model.py](../../src/axi/model.py) · [test_model_accounting.py](../../tests/test_model_accounting.py) · [test_session.py](../../tests/test_session.py)  
남길 증거 — 고정한 모델 식별값과 사용량 기록

- [ ] `MODEL01-01` 로컬 모델을 선택하지 않은 정산·표 조회에서 모델 목록 조회까지 0회인지 확인한다.
- [ ] `MODEL01-02` 모델 이름이 겹치거나 정확한 ID가 없을 때 자동 다운로드 없이 사유를 표시한다.
- [ ] `MODEL01-03` 첫 응답 전후 모델 해시·문맥·옵션을 고정한다. 세션 도중 모델이 바뀌면 이전 결과와 섞지 않는다.
- [ ] `MODEL01-04` 호출·재시도·실제 토큰·서버 시간·전체 시간을 분리한다. 누락된 수치를 0으로 채우지 않는다.
- [ ] `MODEL01-05` 요청·시간·문맥 예산의 마지막 허용 호출과 초과 호출을 구분한다.

## MODEL02

**연결 실패와 동시 요청** · S05 S06 · 기본

선행 [MODEL01](MODEL.md#model01)  
검토 위치 [test_generation_slot.py](../../tests/test_generation_slot.py) · [test_interrupted_answer.py](../../tests/test_interrupted_answer.py) · [test_chat_budget.py](../../tests/test_chat_budget.py)  
남길 증거 — 모의 서버 오류별 결과와 복구 상태

- [ ] `MODEL02-01` 두 프로세스에서 동시에 생성을 요청한다. 한 요청의 응답이 다른 작업에 붙지 않아야 한다.
- [ ] `MODEL02-02` 연결 거절·응답 지연·중간 단절을 따로 재현한다. 부분 출력을 완료 처리하지 않는다.
- [ ] `MODEL02-03` 비정상 형식과 필수 필드 누락을 각각 거부한다. 모델 응답이 권한을 늘리지 못하게 한다.
- [ ] `MODEL02-04` 메모리 부족을 모의한다. 남은 예산과 사용자 설정에 맞는 대체 경로만 허용한다.
- [ ] `MODEL02-05` 서버 중단 중 원문 조회와 정산을 실행한다. 복구 후 검증한 미완료 작업만 재개한다.

## MODEL03

**실제 보유 모델 확인** · S05 · 모델

선행 [MODEL02](MODEL.md#model02)  
검토 위치 [READINESS.md](../../docs/offline/READINESS.md) · [model.py](../../src/axi/model.py) · [test_offline_kit.py](../../tests/test_offline_kit.py)  
남길 증거 — 실제 런타임·가중치·질문별 결과

- [ ] `MODEL03-01` 허가된 장치의 보유 모델과 실제 태그·다이제스트·양자화·런타임을 기록한다.
- [ ] `MODEL03-02` 모델 없이 kit-check를 실행해 기본 5건과 화면 유무를 기록한다. BASIC_ONLY를 생성 성공에 넣지 않는다.
- [ ] `MODEL03-03` 동일 모델로 일반 질문·문서 인용·대조 질문·두 대화의 후속 문답을 검사한다. 최대 7회와 실제 횟수를 비교한다.
- [ ] `MODEL03-04` 출처가 없는 질문에서 근거를 꾸며내는지 점검한다. 원문과 인용 줄을 별도로 대조한다.
- [ ] `MODEL03-05` 실제 서버를 중단·복구한 뒤 같은 고정값을 확인한다. 새 모델이면 새 시도로 남긴다.

## MODEL04

**국소 판단과 새 계획** · S05 S06 S11 · 기본

선행 [APP05](APP.md#app05) · [MODEL02](MODEL.md#model02)  
검토 위치 [__main__.py](../../src/axi/__main__.py) · [model.py](../../src/axi/model.py) · [transform.py](../../src/axi/transform.py)  
남길 증거 — 결정적 경로와 생성 경로의 선택 이유

- [ ] `MODEL04-01` 확정된 요구와 미해결 요구를 나눈다. 이미 해결한 부분이 모델 입력에 다시 포함되지 않게 한다.
- [ ] `MODEL04-02` 해결할 함수·입력 계약·최근 실패만 보낸 경우와 전체 허용 문맥의 입력 크기를 대조한다.
- [ ] `MODEL04-03` 모델이 반환한 변경안을 제한된 편집 형식으로 변환한다. 자유 명령문은 실행하지 않는다.
- [ ] `MODEL04-04` 실패 시 같은 계획의 반복을 감지한다. 국소 수정·새 계획·사용자 질문으로 넘어간 사유를 기록한다.
- [ ] `MODEL04-05` 모의 응답에서 판단 범위를 벗어난 쓰기와 호출 예산 초과를 거절한다.

## MODEL05

**실제 요청 한 건 완주** · S05 S06 S16 · 모델+격리

선행 [MODEL03](MODEL.md#model03) · [MODEL04](MODEL.md#model04) · [APP09](APP.md#app09)  
검토 위치 [FIRST_MISSION.md](../../docs/FIRST_MISSION.md) · [ui.py](../../src/axi/ui.py) · [storage.py](../../src/axi/storage.py)  
남길 증거 — 실제 한국어 요청·실행·검수·반영 기록

- [ ] `MODEL05-01` 경험이 없는 사본에서 한국어 요구를 확정하고 최초 풀이 비용을 기록한다.
- [ ] `MODEL05-02` 모델의 첫 수정안이 틀린 경우 검수 실패를 한 번 돌려준다. 수정에 성공하지 못해도 최초 실패를 남긴다.
- [ ] `MODEL05-03` 동일 입력으로 승인 경험을 적용한다. 새 판단에 사용한 호출과 생략한 호출을 분리한다.
- [ ] `MODEL05-04` 모델 없이 재실행해 결정적인 결과와 미해결 수정 요청의 상태를 구분한다.
- [ ] `MODEL05-05` 사본 반영을 승인하고 결과물을 다시 연다. 이후 복귀와 검토 기록까지 확인한다.

[진행 기록 갱신](LOG.md) · [전체 작업표로 돌아가기](README.md)
