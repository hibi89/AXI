# AXI · 완성까지 남은 작업

**[현재 위치와 다음 한 건](LOG.md) → [DEMO-A 연결 시연](../ULTIMATE_BLUEPRINT.md)** · [완성 설계도](../ULTIMATE_BLUEPRINT.md) · [첫 통합 시험](../FIRST_MISSION.md) · [현재 실행본](../RESUME.md)

2026-12-26 KST · [분해 기준 커밋](https://github.com/hibi89/AXI/commit/10905d3e53c83bcee8416923f7bd9478529a3b9e) · dev/axi-v1

사용자가 요청한 프로그램 수정을 끝낸 뒤, 검증한 절차를 다른 프로젝트에 옮겨 쓰고, 외부 서비스가 끊겨도 로컬에서 계속 일할 수 있게 한다. **첫 시연은 입고 프로그램 수정**이다. 거래처별로 같은 전표를 구분하고 충돌을 보류한다. 실제 변경 전에는 시험·수정안·복원 지점을 보여 준다.

## 초기 기준 시험 3건 · 이전 기록

|순서|시작할 ID|멈춰도 이어갈 수 있는 결과|
|---|---|---|
|1|[BASE01-01~06](BASE.md#base01)|HEAD·소스·ZIP·시험 이름·실제 대상 버전·OS·생략 사유를 연결한 목록. 다른 버전끼리 통과를 합치지 않는다.|
|2|[APP01-01~05](APP.md#app01)|공개 8개 예제를 24개 작업 명세와 별도 기대값으로 변환한다. 제품 실행 전에 입력과 정답 분리를 확인한다.|
|3|[APP02-01~06](APP.md#app02)|같은 후보에서 자동 L1 24회와 명시적 AXNODE 24회를 대조한다. 결과가 다르면 첫 불일치부터 재현한다.|

첫 작업 뒤 R4 준비는 [BASE02](BASE.md#base02)·[BASE04](BASE.md#base04)·[BASE05](BASE.md#base05)에서 독립적으로 이어간다. [계측 준비](GPU.md#gpu01)와 [Pocket 비교](MOVE.md#move06)도 실제 장치 없이 시작할 수 있다. 개발을 새로 요청받았을 때 사용하는 작업표다.

## 9개 분야 · 75개 묶음 · 409개 체크 항목

|분야별 작업표|묶음|항목|예상 작업시간|첫 묶음|
|---|---:|---:|---:|---|
|[BASE · 기준본과 복구](BASE.md)|7|38|20~40|[BASE01](BASE.md#base01)|
|[APP · 한 문장으로 프로젝트 수정](APP.md)|9|49|60~120|[APP01](APP.md#app01)|
|[ZERO · AX ZERO 경험 학습](ZERO.md)|6|32|40~80|[ZERO01](ZERO.md#zero01)|
|[NODE · AXNODE 실행과 전이](NODE.md)|7|39|40~80|[NODE01](NODE.md#node01)|
|[MODEL · 실제 로컬 모델](MODEL.md)|5|25|40~80|[MODEL01](MODEL.md#model01)|
|[EVAL · 다섯 분야의 독립 비교](EVAL.md)|17|94|80~180|[EVAL01](EVAL.md#eval01)|
|[GPU · 4GB 최적화와 실기기](GPU.md)|5|28|30~70|[GPU01](GPU.md#gpu01)|
|[WIN · 작업대·패키지·PC 인수](WIN.md)|6|32|40~80|[WIN01](WIN.md#win01)|
|[MOVE · 단절 대비·USB·휴대폰](MOVE.md)|13|72|100~220|[MOVE01](MOVE.md#move01)|
|전체|75|409|450~950|[진행 기록](LOG.md)|

기존 거친 추정을 분야별로 유지했다. 앞 여덟 분야의 산술 합은 350~730시간, MOVE 전체는 100~220시간이다. PC 독립 실행에는 MOVE01~03도 필요하므로 앞 여덟 분야의 합만으로 PC 인수 시점을 계산할 수 없다. 장치·검토자 대기, 서비스 한도, 연구 가설 실패에 따른 추가 개발은 일정에 반영되지 않았다. 실제 작업 시간을 묶음별로 기록해 다시 추정한다. 체크 수로 완성률을 계산하지 않는다.

## 합격을 판단하는 순서

|관문|해당 작업|확인할 핵심|
|---|---|---|
|R4 · S01~04|[BASE07](BASE.md#base07)|같은 후보의 복구·권한·설치 증거와 생략 사유|
|D01~08 · P01~06|[APP02](APP.md#app02) → [APP04](APP.md#app04) → [APP09](APP.md#app09)|계산 정답과 실제 프로젝트 수정·승인·복귀를 구분|
|P07~10|[ZERO06](ZERO.md#zero06) → [NODE06](NODE.md#node06) → [NODE07](NODE.md#node07)|추출·전이·범위 밖 거부·사본 철회|
|실제 모델|[MODEL05](MODEL.md#model05)|한국어 요청으로 첫 과제와 재사용 경로를 같은 조건에서 비교|
|G1·G2·G3·G6|[WIN04](WIN.md#win04) → [WIN05](WIN.md#win05)|후보 동결, 빌드, 손실 방지, 독립 원형 호환, 사용자 흐름|
|G4|[EVAL09](EVAL.md#eval09) → [EVAL10](EVAL.md#eval10) → [EVAL17](EVAL.md#eval17)|분야별 B0~B5 전수 비교와 독립 채점. [참조 C](EVAL.md#eval11)는 별도 승인·사전 등록 조건|
|G5 · PC 단절|[GPU05](GPU.md#gpu05) · [MOVE03](MOVE.md#move03)|8시간 실기기 운전, 망 분리 재부팅, 로컬 모델 중단과 복구|
|G7 · PC 인수|[WIN06](WIN.md#win06)|별도의 기술·연구 감사, 지적별 재시험과 소유자 판단|
|USB·폰 확장|[MOVE05](MOVE.md#move05) → [MOVE13](MOVE.md#move13)|장치별로 열람·이전·연동·단독 연산 증거 구분|

PC 인수와 휴대 연구는 각각 결론을 낸다. GPT-6.3 Astra급 이상이라는 주장은 허용된 참조 C와 동일 조건으로 비교한 분야에 한정한다. 비교가 없다면 미입증이다. [사전 성능 기준](../EXPERIMENT_PROTOCOL.md)을 유지하며 공개 문제로 미지 성능을 주장하지 않는다.

<a name="rules"></a>

## 작업 규칙

**작업 선택** — 최종 결과에서 누락된 증거를 찾아 관련 ID를 묶는다. DEMO-A에서 여러 기능을 작게 연결하고 가장 위험한 실패부터 고친다. 선행 링크는 해당 묶음을 완주하기 위한 직접 의존성이다. 일부만 가능한 경우 독립된 준비 항목부터 수행하고, 선행 증거가 필요한 판정은 열어 둔다. [S01~S20의 원래 의존성](../IMPLEMENTATION_PLAN.md)은 최종 인수 때도 적용한다. 준비와 통합 판정을 혼동하지 않는다.

**증거와 상태** — 이미 구현된 코드가 있으면 먼저 같은 조건의 증거를 찾아 연결한다. 신규 후보에 적용되지 않는 과거 결과는 기준선으로 남긴다. 각 항목의 체크는 해당 작업의 산출물과 검증 기록이 있다는 뜻이다. 연구 결과가 불리해도 측정 자체는 완료될 수 있다. 합격·실패·미측정은 [진행 기록](LOG.md)에 따로 적는다. 필수 통과 조건이 실패한 상태로 다음 관문을 닫지 않는다.

**실패와 재개** — 재현 입력 보존 → 원인 기록 → 최소 수정 → 같은 입력 재시험 → 관련 회귀 → 후보가 바뀌면 영향받은 증거 갱신. 진행 도중에는 작업 ID와 실행 번호로 복구한다. 기존 ID는 재사용하거나 다시 매기지 않는다. 더 나눌 때는 기존 ID 뒤에 소문자를 붙인다. 새로 만든 보고서와 체크, 진행 기록을 같은 커밋에서 갱신한다.

|환경 표기|선행 조건과 대체할 수 있는 작업|
|---|---|
|기본·Windows|이미 허용된 무료 클라우드와 공개 합성 자료만 사용한다. Windows는 해당 표준 실행기다. Windows 11 실기기와 구별한다.|
|격리|도구·파일·시간·네트워크 경계가 검증된 실행기다. 없으면 사본·수정안·정적 검토만 진행한다.|
|모델·장치|허가된 실제 보유 모델, 또는 별도로 허용된 Windows 11 Pro·GTX 1050 Ti 4GB·RAM 16GB 장치다. 요청자의 노트북을 사용하지 않는다.|
|표본·독립|허가된 독립 원형 표본, 또는 별도 문제 작성자·검토자다. 자체 검사를 독립 판정으로 대체할 수 없다.|
|참조|사용자가 별도로 허용한 비교 대상과 자료 범위가 있어야 한다. 미확보 시 C만 NOT_RUN이다.|
|USB·Android·iOS|각각 별도 허용된 시험 매체와 실제 기기다. 모의 결과와 구분한다.|

플러스 기호로 연결한 환경은 해당 통합 판정에 모두 필요하다. 필요한 환경이 없으면 해당 행에 NOT_RUN 사유와 재개 조건을 남기고 다른 준비 항목을 진행한다. 사용자가 맡긴 범위 밖의 외부 전송, 결제, 개인 자료 접근, main 병합·배포를 이 표가 허용하지 않는다.

## S01~S20 역색인

현재 구현과 남은 조건은 [단계별 상세](../NEXT_STEPS.md), [검토 절차](../ACCEPTANCE_QUEUE.md), [실험 이력](../EXPERIMENT_INDEX.md)을 함께 본다.

|기존 단계|연결된 작업 묶음|
|---|---|
|S01|[BASE01](BASE.md#base01) · [BASE02](BASE.md#base02) · [BASE03](BASE.md#base03) · [BASE07](BASE.md#base07) · [WIN03](WIN.md#win03)|
|S02|[BASE04](BASE.md#base04) · [BASE07](BASE.md#base07) · [APP01](APP.md#app01) · [APP04](APP.md#app04) · [APP05](APP.md#app05)|
|S03|[BASE01](BASE.md#base01) · [BASE05](BASE.md#base05) · [BASE07](BASE.md#base07) · [APP09](APP.md#app09) · [MOVE02](MOVE.md#move02) · [MOVE04](MOVE.md#move04) · [MOVE05](MOVE.md#move05)|
|S04|[BASE06](BASE.md#base06) · [BASE07](BASE.md#base07) · [APP04](APP.md#app04) · [APP06](APP.md#app06) · [APP09](APP.md#app09)|
|S05|[MODEL01](MODEL.md#model01) · [MODEL02](MODEL.md#model02) · [MODEL03](MODEL.md#model03) · [MODEL04](MODEL.md#model04) · [MODEL05](MODEL.md#model05) · [GPU01](GPU.md#gpu01) · [GPU02](GPU.md#gpu02) · [GPU03](GPU.md#gpu03) · [GPU04](GPU.md#gpu04) · [MOVE01](MOVE.md#move01) · [MOVE03](MOVE.md#move03) · [MOVE11](MOVE.md#move11) · [MOVE12](MOVE.md#move12)|
|S06|[APP02](APP.md#app02) · [APP03](APP.md#app03) · [APP04](APP.md#app04) · [APP05](APP.md#app05) · [APP06](APP.md#app06) · [APP07](APP.md#app07) · [APP08](APP.md#app08) · [APP09](APP.md#app09) · [MODEL02](MODEL.md#model02) · [MODEL04](MODEL.md#model04) · [MODEL05](MODEL.md#model05) · [GPU02](GPU.md#gpu02)|
|S07|[APP01](APP.md#app01) · [APP02](APP.md#app02) · [APP06](APP.md#app06) · [APP07](APP.md#app07) · [APP08](APP.md#app08) · [EVAL01](EVAL.md#eval01) · [EVAL03](EVAL.md#eval03) · [EVAL04](EVAL.md#eval04) · [EVAL05](EVAL.md#eval05) · [EVAL06](EVAL.md#eval06) · [EVAL07](EVAL.md#eval07) · [EVAL09](EVAL.md#eval09)|
|S08|[APP08](APP.md#app08) · [EVAL01](EVAL.md#eval01) · [EVAL02](EVAL.md#eval02) · [EVAL03](EVAL.md#eval03) · [EVAL09](EVAL.md#eval09) · [EVAL10](EVAL.md#eval10)|
|S09|[ZERO01](ZERO.md#zero01) · [ZERO02](ZERO.md#zero02)|
|S10|[ZERO02](ZERO.md#zero02) · [ZERO03](ZERO.md#zero03) · [ZERO04](ZERO.md#zero04) · [ZERO06](ZERO.md#zero06)|
|S11|[APP02](APP.md#app02) · [APP03](APP.md#app03) · [ZERO03](ZERO.md#zero03) · [ZERO04](ZERO.md#zero04) · [ZERO05](ZERO.md#zero05) · [NODE07](NODE.md#node07) · [MODEL04](MODEL.md#model04)|
|S12|[NODE01](NODE.md#node01) · [NODE02](NODE.md#node02) · [NODE03](NODE.md#node03) · [WIN05](WIN.md#win05)|
|S13|[NODE03](NODE.md#node03) · [NODE04](NODE.md#node04)|
|S14|[NODE04](NODE.md#node04) · [NODE05](NODE.md#node05) · [EVAL08](EVAL.md#eval08) · [WIN05](WIN.md#win05)|
|S15|[ZERO06](ZERO.md#zero06) · [NODE06](NODE.md#node06) · [NODE07](NODE.md#node07)|
|S16|[ZERO04](ZERO.md#zero04) · [ZERO06](ZERO.md#zero06) · [NODE05](NODE.md#node05) · [NODE06](NODE.md#node06) · [NODE07](NODE.md#node07) · [MODEL05](MODEL.md#model05) · [EVAL10](EVAL.md#eval10) · [WIN04](WIN.md#win04)|
|S17|[EVAL02](EVAL.md#eval02) · [EVAL10](EVAL.md#eval10) · [EVAL11](EVAL.md#eval11) · [EVAL12](EVAL.md#eval12) · [EVAL13](EVAL.md#eval13) · [EVAL14](EVAL.md#eval14) · [EVAL15](EVAL.md#eval15) · [EVAL16](EVAL.md#eval16) · [EVAL17](EVAL.md#eval17) · [GPU01](GPU.md#gpu01) · [GPU02](GPU.md#gpu02) · [GPU03](GPU.md#gpu03) · [GPU04](GPU.md#gpu04) · [GPU05](GPU.md#gpu05) · [WIN04](WIN.md#win04) · [WIN06](WIN.md#win06)|
|S18|[EVAL03](EVAL.md#eval03) · [EVAL04](EVAL.md#eval04) · [EVAL05](EVAL.md#eval05) · [EVAL06](EVAL.md#eval06) · [EVAL07](EVAL.md#eval07) · [EVAL08](EVAL.md#eval08) · [EVAL09](EVAL.md#eval09) · [EVAL10](EVAL.md#eval10) · [EVAL11](EVAL.md#eval11) · [EVAL12](EVAL.md#eval12) · [EVAL13](EVAL.md#eval13) · [EVAL14](EVAL.md#eval14) · [EVAL15](EVAL.md#eval15) · [EVAL16](EVAL.md#eval16) · [EVAL17](EVAL.md#eval17) · [WIN04](WIN.md#win04) · [WIN06](WIN.md#win06)|
|S19|[APP03](APP.md#app03) · [APP09](APP.md#app09) · [EVAL04](EVAL.md#eval04) · [WIN01](WIN.md#win01) · [WIN02](WIN.md#win02) · [WIN03](WIN.md#win03) · [WIN04](WIN.md#win04) · [WIN05](WIN.md#win05) · [WIN06](WIN.md#win06) · [MOVE06](MOVE.md#move06) · [MOVE07](MOVE.md#move07) · [MOVE08](MOVE.md#move08) · [MOVE09](MOVE.md#move09) · [MOVE10](MOVE.md#move10) · [MOVE13](MOVE.md#move13)|
|S20|[BASE03](BASE.md#base03) · [GPU03](GPU.md#gpu03) · [GPU05](GPU.md#gpu05) · [WIN03](WIN.md#win03) · [WIN04](WIN.md#win04) · [WIN05](WIN.md#win05) · [WIN06](WIN.md#win06) · [MOVE01](MOVE.md#move01) · [MOVE02](MOVE.md#move02) · [MOVE03](MOVE.md#move03) · [MOVE04](MOVE.md#move04) · [MOVE05](MOVE.md#move05) · [MOVE06](MOVE.md#move06) · [MOVE07](MOVE.md#move07) · [MOVE08](MOVE.md#move08) · [MOVE09](MOVE.md#move09) · [MOVE10](MOVE.md#move10) · [MOVE11](MOVE.md#move11) · [MOVE12](MOVE.md#move12) · [MOVE13](MOVE.md#move13)|
