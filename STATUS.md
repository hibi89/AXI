## 2027-01-02 · AXI 0.9.1 개인 작업실

[Windows x64 ZIP · 13.24 MB](https://github.com/hibi89/IL-LABS-VonNeumann/raw/7f5f5db7731c32d534cc9c74cd68f7ef17278164/desk-dist/0.9.1/AXI-Windows-x64.zip) · [설치와 첫 업무](desk-dist/README.md) · [검증 기록](reports/53183440785/summary.md) · [AX ZERO 1.7 평가](reports/53177628252/summary.md)

압축을 모두 풀고 **AXI.exe**를 실행합니다. 시작 메뉴 등록은 **Install.cmd**를 사용합니다. 표 검산과 정산, 문서 교체, 제한된 Python 식 수정은 모델 없이 가능합니다. CPU용 4B 모델은 선택 시 별도로 약 2.51 GB를 받습니다. 서명하지 않은 연구판입니다.

- 04시 06분 KST · [R083 전체 검사](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53183971298) 성공. Windows 623 통과·1 건너뜀, Ubuntu 551 통과·73 건너뜀. R081 소스 b16bf07, 다운로드 7f5f5db, 검증 5b3c55b. 실기기 GPU 미검증.
- R081에서 실제 Windows 설치와 한글 경로 모델 응답, Ubuntu 격리 실행을 확인했습니다. R083은 공개 ZIP을 다시 받아 검증했습니다. 연구용 임시 워크플로를 제거했습니다.
- 승인된 표 조건 재사용으로 Windows 검산 중앙값이 3.025 ms에서 1.008 ms로 줄었습니다. 합성 표 100개에 대한 결과입니다. 모델 추론과 작업 저장 시간은 포함하지 않습니다.
- 다음 APP03-05~06에서 후보 선택 직후와 재시작 뒤 파일 변경을 검사합니다. A·B 고정 예제를 넘어선 적용은 별도 검증이 필요합니다. 개발 브랜치와 main에 병합하지 않았습니다.

---

2027-01-02 02시 42분 KST · [AX ZERO 1.6 고정 ZIP](https://github.com/hibi89/IL-LABS-VonNeumann/raw/a73dff3e517e7e4c1a06027cdc468f1e0626ebf0/zero-dist/1.6/AX-ZERO.zip) · [R066 표·메모](reports/53172754813/summary.md) · [R066 순서·배정](reports/53173057942/summary.md)

- `research/axi-speed`의 첫 실험에서 새 순서 8/16, 일대일 배정 12/16, 표와 메모 6/24를 해결했다. 4B 첫 제안은 7/16, 2/16, 7/24였다. 각 분모와 표현 변경 시험을 구분한다. 별도 안전 질문은 표 8개와 순서·배정 12개를 모두 보류했다. 4B가 다시 쓴 질문은 순서 0/8, 배정 2/8로 취약했다.
- [1.6 고정 a73dff3](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53172516490)에서 전체 611개를 실행했다. Windows 610개 통과와 1개 건너뜀, Ubuntu 534개 통과와 77개 건너뜀이다. 재생한 Windows 모델 응답은 Ubuntu와 같은 기록이다. 1.3~1.5의 고정 결과와 1.2 재빌드도 확인했다.
- [개발용 R067C 2d8539a](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53174742969)에서 같은 문제를 다시 실행해 순서 13/16, 배정 15/16, 표 14/24를 확인했다. [남은 표현과 실패](reports/53174742969/linux.jsonl)를 보존한다. R067B의 접두어 위치, 양 실행기 불일치와 메타데이터 오류를 고쳤다. 이후 검사에는 이 자료를 첫 해결 근거로 다시 사용하지 않는다. 다음 연구 범위는 새로운 말로 설명한 업무 규칙에서 조건을 분리하고 반례로 재검사하는 것이다. 개발판 P123과 AXNODE 승인 동작은 바꾸지 않는다.

2027-01-01 22시 18분 KST · [AX ZERO 1.2](docs/speed/ZERO.md) · [실행 ZIP](https://github.com/hibi89/IL-LABS-VonNeumann/raw/1df0505c6e4b72708059811307f11438f0870493/zero-dist/AX-ZERO.zip) · [사용법](zero-dist/README.md) · [검증 이력](reports/53138238767/runs.json)

- R029~050. `research/axi-speed`에만 반영했다. [실행본 고정 1df0505](https://github.com/hibi89/IL-LABS-VonNeumann/tree/1df0505c6e4b72708059811307f11438f0870493) 다음에 증거를 추가했다. [R050 재현 70657a3](reports/53143606590/summary.md)에서 양쪽 공개 다운로드와 네 판본의 입력 재생을 확인했다. 임시 실행 워크플로는 제거했다. 제품 개발판 P123과 기본 AXNODE 승인 동작을 유지한다.
- [R049](reports/53142585441/summary.md)에서 실제 4B가 제안한 식의 다수결은 양쪽 0/8이었다. 공동 반례 확인 시에만 교정하면 Windows 5/8, Ubuntu 4/8이다. 새 조합 8종에서 모든 입력을 검산하면 각각 512건 정답, 오답·보류 0건이다. 사람이 작성한 문법 범위다. [R042](reports/53139118897/summary.md)의 최초 미지원 8종은 1.0이 전부 보류했고 1.1에서 사람이 문법을 보강했다.
- [R048](reports/53142720354/summary.md)의 오류를 넣은 업무 128종에서 공동 반례 검출은 14종에서 128종으로 늘었다. 혼합 256종에서 가설 단독의 오답은 36건에서 0건으로 줄고 보류는 384건 늘었다. 두 ZIP 모두 매번 검산한 최종 결과는 24,576건 정답이다. [R047B](reports/53142479671/summary.md) 전체 564건은 Windows 563건 통과·1건 건너뜀, Ubuntu 487건 통과·77건 건너뜀이다.
- 다음 연구 R051. 1.2를 고정하고 문형 밖 자유 표현, 단위 혼동과 조건 누락을 섞은 미사용 자료로 잘못 해석한 뒤 계산을 승인하는 비율과 과도한 보류를 함께 측정한다. 채점 후에 수정한 문형은 첫 결과와 분리한다. 실제 GPU, USB·휴대폰, Ollama 실설치와 독립 검수는 미확인이다.

2027-01-01 KST · [R026~028 반례 생성과 공통 오류](docs/speed/COUNTEREXAMPLE.md) · 277f7e7 → 0f99c2c → 083e793. R026 점등 오답 64건 교정. 신규 R027 기존과 동률 Windows 3/8, Linux 4/8. R028 사람이 소비 제약을 제공한 뒤 구슬 64건 교정. 기본값 유지, 임시 워크플로 제거. 다음 R029 제약 독립 추출과 미사용 유형 평가.

2027-01-01 KST · [R024~025 검사식 자기 검증](docs/speed/CONDITION_REVIEW.md) · 432aaee → 1a34a57. 오디오 회귀에서 양 OS 모두 보류 64건을 복구했다. 신규 업무는 기존과 같은 3/8, 192 정답·64 오답·256 보류다. 기본값 유지, 임시 워크플로 제거. 다음 R026은 실행 불가 검사식과 공통 경계 오류를 분리한다.

2027-01-01 KST · [R020~023 AX ZERO 자동 검사 조건](docs/speed/DISCOVERY.md) · 7a9b259 → a2ada89 → ec4250d → c6119d6 → 9924080. 탐색 R022 테두리 분기 교정 성공. 신규 R023 양 OS 기존 3/8 → 2/8, 128 정답·0 오답·384 보류. 과잉 보류로 채택 기준 미달. 기본값과 AXNODE 승인 유지, 임시 워크플로 제거. 다음 R024 조건 자체의 반례 검사.

2027-01-01 KST · [R017~019 AX ZERO 정답 없는 검증](docs/speed/SELF_CHECK.md) · 8a3ffc7 → 8d751ab → 31700c2. 4B 후보를 고정하고 업무 4종에 사람이 명시한 속성을 적용했다. R019 OS별 6/14 완전 해결, 384 정답·0 오답·512 보류. 사후 연구 전용, AXNODE 승인과 기본값 변경 없음. 임시 워크플로 제거. 다음 R020은 새 업무에서 규칙 사전 고정 후 재검증한다.

2027-01-01 KST · [R014~016 미해결 교정·신규 영역](docs/speed/EXTEND.md) · 1a9d9cb → eaa4bb4 → 7ebcde7. OS별 기존 5/5, 신규 6/8→7/8. 후속 배송 오류 2건, 추가 참조 답 1건으로 보완 후 새 192건 통과. 시험 원장 한정, 임시 워크플로 제거. 다음 R017은 참조 답 없는 조건 검증이다.

2027-01-01 KST · [R012·013 AX ZERO 실패 진단과 교정](docs/speed/SELF_REPAIR.md) · 935abaa → b950f16. 교정 후 OS별 12/16 등록, 144/192 정답·48 보류. 신규 4종 중 Linux는 일반 재시도와 동률이라 일관된 우위 보류. 임시 시험 원장 전용, 기본값 유지, 워크플로 제거. 다음 R014 독립 업무 재검증.

2027-01-01 KST · [R010·011 새 업무에서 AXNODE 재사용](docs/speed/NEW_TASKS.md) · c3e1400 → 976434e. R011 준비 포함 24건 총시간 Windows 45.1%, Linux 24.9% 단축. 정답 12→18, 12→12. 모델 초안 검증 미달과 미등록 오답이 있어 제품 기본값 유지. 임시 워크플로 제거. 다음 R012는 태그 구문 오류와 재고 오답 검사다.

2027-01-01 KST · [R009 AX ZERO와 4B](docs/speed/EXPERIENCE_4B.md) · ae51da5, 두 OS 216건. 절반 등록에서 4B 12→6회, 모두 등록 시 0회. 기존 규칙 유지. 공통 정답 Windows 11건, Linux 7건으로 양 OS 통과 보류. 서버 종료 후 OS별 4건과 게시 직전 철회 검사 통과. 임시 워크플로 제거. 다음 R010은 규칙 밖의 새 계약과 모델 거부 원인 대조다.

2027-01-01 KST · [R008 Qwen3-4B CPU와 AXI 정산](docs/speed/MODEL_4B.md) · a90a974 → febc1d2 고해상도 재검사. guard는 점검만 8~13ms 단축, 전체 가속 기준 미달. 모델 정답 Windows 10/12, Linux 11/12. 기본값 유지, 임시 워크플로 제거. 다음 R009는 정산 키 오류와 모델 호출 필요성 검증이다.

2027-01-01 KST · [SPEED-01 R004~007 정책 선택](docs/speed/ROUTING.md) · 최종 비교 1위 guard · Windows 14.12%, Linux 16.61% 평균 단축 · 1079568회 조회 불일치 0건. 최종 시험 9bbd57b0. 임시 워크플로 제거. 연구 브랜치 한정, 제품 기본값 유지. 다음 R008은 정책을 고정하고 새로운 공개 프로젝트에서 호출 순서와 실제 도구 전체 지연을 함께 측정한다.

2027-01-01 KST · [SPEED-01 R001~003 실파일 결과](docs/speed/REAL_FILES.md) · H → J → I 자동 선택과 캐시 보관 제어를 시험했다. 최종 시험 d790f95, Linux·Windows 3회차 총 652,800회 조회 불일치 0건. 반복에서 keepM은 LRU 대비 17~19% 단축했지만 MRU보다 느렸다. 제품 채택 보류. 임시 워크플로 제거. 다음 R004는 실제 작업 순서에서 단순 정책과 비교한다. P123과 모델 검증은 별도다.

2027-01-01 KST · [Z007·008 H~M 숨은 주기 비교](docs/speed/PERIODS.md) · 합성 기본 비용은 J, 분석비 5배는 H 우세. 다음 SPEED-01 R001에서 D·H·J를 실파일로 비교한다. 제품 채택 전이다.

2027-01-01 KST · [Z005·006 탐색 정책 A~G](docs/speed/EXPLORATION.md) · 변화 감지 D는 기존 6종 대비 이득이 작고 16단계 전환을 놓쳤다. D·G 실측 전 3판 채택 보류. 다음 SPEED-01 R001.

2027-01-01 KST · [Z004 학습 비용 조절](docs/speed/LEARNING_COST.md) · Z002 대비 6종 합산 모의 총비용 0.421% 감소. 주기 변경 손해와 판단 비용 민감성으로 채택 보류. 실파일 R001 미실행.

**2027-01-01 KST · [AX ZERO 설계 2판](docs/AX_ZERO_OPTIMIZATION.md)** · 추가 학습으로 회수할 시간과 탐색·검증 비용을 비교해 간격과 중지·재개를 결정한다. ZERO05-06f~h는 구현·검증 전이다. 기존 P123과 SPEED-01 R001 순서 유지.

2027-01-01 KST · [AX ZERO 경험량에 따른 파일 접근 예측 Z001~003](docs/speed/EXPERIENCE.md) · 4,096건 누적 모의 비용 기준 정확 반복 59.00% 절감, 무작위 0.48% 손해. 실기기 성능과 구분한다. 적용 보류, 다음 실파일 R001.

**2027-01-01 KST · [AX ZERO 연산 최적화 설계](docs/AX_ZERO_OPTIMIZATION.md)** — 병목 관찰, 후보 조합, 별도 검증, 허용된 설정 자동 선택과 복귀를 ZERO05-06a~e에 연결했다. 설계 단계이며 실행기는 미구현이다. 제품 P123, 속도 SPEED-01 R001 순서는 유지한다.

2027-01-01 KST · [푸리에 미리 읽기 F001·F002](docs/speed/FOURIER.md) · 합성 비용 모형만 비교했다. 기본 적용 보류. 다음 SPEED-01 R001 실파일 읽기·분석은 아직 미실행이다.

**[AXI 속도 연구실](docs/speed/README.md)** · [실험 이력](docs/speed/LOG.md) · [새 회차 양식](docs/speed/TEMPLATE.md)

2027-01-01 KST · `research/axi-speed` 전용 연구 기록이다. 첫 시험은 SPEED-01 프로그램 읽기·분석 시간 분리다. 실기기 시험은 미실행이며 제품 개발판의 P123 순서는 유지한다. 아래는 분기 당시 제품 기록이다.

**2027-01-01 · 장기 제품 구상**　[Pocket·Stick·Core·Home·Enterprise와 4B 기기 시험 계획](docs/PRODUCTS_AND_DEVICES.md)을 별도로 보존했다. 가칭과 시험 가설이며 실기기 인수 전이다. 개발 대기와 P123 순서를 유지한다.

**2027-01-01 KST · 필수 설계 반영 · 대기 유지**　[병렬 재검증과 부분 재계산](docs/PARALLEL_RECHECK.md)을 APP03-05~06과 NODE05에서 확인한다. 피카소 제안 #1을 반영했다. 다음 개발은 기존 P123이며, 이 기능의 첫 검사는 NODE05-01a다. 구현·성능 시험은 아직 하지 않았다.

## 2026-12-30 20:52 KST · NEW-02/03 중간 저장 · 대기

[실험 기록](docs/AXI_FIRST_SOLUTION_LAB.md) · [새 12개 비교](reports/52742850860/summary.md) · [격리 결과](reports/52744201408/summary.md)

20:19 KST부터 약 33분 진행 후 요청에 따라 조기 중지했다. 이번 연구용 Actions 워크플로를 제거했다. 자동 재개하지 않는다. 앞선 진행 중 표시는 당시 기록이다.

- 새 합성 정수 업무 12개에서 Linux CPU 3회 모두 직접 생성은 3개 통과·12호출, 탐색과 최대 두 질문은 7개 통과·4호출이었다. 온도 계산 오답 1개, 보류 4개가 남아 자동 적용하지 않는다. Windows 모델 첫 호출 종료는 다음 러너에서 재현되지 않았고 원인 미확인이다.
- BASE06·APP04 임시 파일 경계 시험을 마쳤다. A·B의 읽기와 변경 미리보기를 확인했다. 격리된 원본 실행은 Linux 고정 합성 자료만 확인했다. Windows 격리, GPU, 실사용 프로젝트, 독립 검수는 미실행이다. 배포판 변경은 없다.
- 다음은 **P123 / APP07~08**이다. 기존 D03의 150/2 → 250/3을 동일 입력으로 사본 전후에 확인하고 D05·06·08과 단일 거래처·잘못된 CSV를 대조한다. 승인·복귀와 B의 AXNODE 전이는 이후에 검증한다. APP03-05~06 공통 경로도 미완료다. 재개 시 별도 실행 허용 범위와 종료된 실험 진입점의 시간 제한부터 확인한다.

## 2026-12-30 20:35 KST · NEW-01/02 최초 수정 경로 대조

[최근 실험](reports/52740901035/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

NEW-01~02에서 등록 답이 없는 제한된 식 수정 24종을 분리해 고정하고 3번씩 두 OS에서 시험했다. 첫 12종에서 전체 재작성 4/12, 탐색 우선 10/12였다. 다음 12종에서 탐색 우선 10/12지만 오채택 1건이 남았다. 다음 P113에서 후보들이 서로 다른 답을 내는 사례로 추가 질의를 비교한다. 기존 작업판에 기본 적용하지 않았다. 23:19 KST까지 연구 진행 중이다.

## 2026-12-30 19:53 KST · AXZ-P04~106 방법 비교 종료

[방법 결정과 수치](docs/AXI_METHOD_DECISION.md) · [연구용 파일](reports/52731637713/axi-review.pyz) · [사용법](docs/AXI_PORTABLE_REVIEW.md) · [최종 확인](reports/52734761312/summary.md)

- 현재 설계에서는 단순 계산을 직접 처리하고 현재 계약에 맞는 검증식만 재사용한다. 미등록 작업은 분해·제안·검증한 뒤 별도로 승인받는다. 정상 교차 비교에서 2/40 → 11/40, 모델 호출 40 → 30이다. 개선은 등록한 10개에서만 나왔고 미등록 30개 중 1개만 통과했다.
- [P101](reports/52732516422/summary.md) Windows 모델 시도 140회 실패와 [P102](reports/52733540786/summary.md) 새 러너 재검사를 함께 봐야 한다. 원인은 미확정이다. [P103](reports/52734010570/summary.md) 장애 차단은 별도 시험이다. [P100](reports/52732100654/summary.md) Windows 단일 회귀 시간 초과 후 [P104](reports/52734165414/summary.md) 분할 회귀에서 518개 통과·1개 건너뜀을 확인했다.
- 다음 연구 DEMO-A/NEW-01은 등록 예시와 겹치지 않는 프로젝트군에서 최초 해결을 평가한다. 기존 제품 작업 APP03-05는 미리보기 후 상태 변경 거부를 제품 경로에 통합하는 일로 유지한다. 연구 경로의 성공을 정식 인수로 올리지 않는다.
- 사용자 PC·목표 GPU·실물 USB·폰·외부 모델 대조·독립 검수는 미실행이다. 연구 전용 워크플로를 제거했다. 예약·배포·병합은 없다. 아래의 진행 중 문구와 미실행 상태는 각 기록 시점 기준이다.

## 2026-12-30 19:30 KST · AXZ-P75~94 두 OS 실모델 검증과 재시작

[최근 실험](reports/52730658504/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

[실모델부터 모델 없는 재시작](reports/52730418607/summary.md)과 [UTF-8 입력 보정](reports/52729949997/summary.md)을 확인했다. Windows와 Linux에서 Qwen3 CPU가 검증한 계산식 4개를 임시 등록한 후 모델과 CLI를 치우고 각각 16회 재사용, 8회 거부했다. Windows는 소켓 차단을 확인하지 않았다. P94 고정 구간 지시는 48/48, 한국어 12/48이다. 미등록 과제 전반은 미달이고 후속은 P95 두 검토기 휴대 사본이다. 19:56 KST까지 진행 중이다. 독립 검수·목표 GPU·물리 USB는 미실행.

## 2026-12-30 18:46 KST · AXZ-P66~74 기존 경로 실모델 대조 3회

[최근 실험](reports/52723273933/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

Linux CPU 실모델로 공개 backend40의 기존 B0~B5 경로를 세 순서에서 비교했다. 매회 등록 10과제는 B0/B1 각 1건, B2 4건, B3~B5 각 10건 통과했다. 별도 사례 68건으로 후보를 만들고 합성 등록한 개발 계약이다. 미등록 30개는 모두 0건이었다. 호출은 B0부터 각각 40·55·49·38·38·38회다. 재시도보다 검증식 직접 사용이 등록 범위에서 유리하다. B5의 반복 적중은 P71에서만 검증했다. 다음 P75는 미등록 입력 표현을 바꾼다. Windows 모델·GPU·독립 검수·외부 최상위 모델 비교 미실행. 19:56 KST까지 진행한다.

## 2026-12-30 18:21 KST · AXZ-P58~65 실제 소형 모델의 실패 지점

[최근 실험](reports/52719815836/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P58~59에서 세션 안의 순수 계산만 재사용했다. P60~65에서는 Qwen3 0.6B Q8_0을 공개 Linux CPU에서 실측했다. 한국어 48건에서 모델로 보류를 해제하지 않는다. backend40에서 형식 재시도만으로 0/40, 한 줄 계산식으로 1/40이었다. 다음 P66은 개발용 10계약의 추가 반례를 채점 입력과 분리하고 후보를 검증한다. 목표 PC·GPU, Windows 모델, 외부 비교와 독립 감사는 미실행이다. 19:56 KST까지 연구 진행 중이다.

## 2026-12-30 18:02 KST · AXZ-P52~57 검토 전달과 메모리 비교

[최근 실험](reports/52717069577/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P52~53은 전달 직전 취소·권한·검증 바이트를 확인했다. P54에서 금액 고정 시 시간 기준을 충족했지만 Windows 금액 변경은 충족하지 않았다. P55~57에서 전체 검사를 유지한 소형 파일 전체 읽기와 대형 선택 보관의 차이를 확인했다. 다음 AXZ-P58은 같은 금액 여부를 미리 알지 못하는 실제 요청 순서에서 재사용 비용을 줄일 수 있는지 비교한다. 이후 명세가 같아도 사람이 승인할 맥락이 달라지면 실행을 보류하도록 연결한다. 19:56 KST까지 진행 중이다.

## 2026-12-30 17:55 KST · AXZ-P48~51 선택적 재계산 근거

[최근 실험](reports/52715730618/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P48의 잘못된 완료 4개와 예외 6개를 P49에서 바로잡았다. P50~51에서는 근거 확인과 승인을 매번 다시 처리하고, 같은 명세에서 완료한 순수 단계만 재사용해 두 OS 모두 측정 기준을 통과했다. 다음 AXZ-P52는 재검증과 소비 사이 파일 변경, 결과 원본의 두 번째 읽기를 피하는 방식, 취소·권한 철회 후 재사용을 시험한다. 19:56 KST까지 진행 중이다.

## 2026-12-30 17:49 KST · AXZ-P41~47 다섯 분야와 재시작 검증

[최근 실험](reports/52714990141/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P41~42 판본과 검증 범위 재개, P43 다섯 분야 연결, P44~45 중단 25개 지점 재개, P46~47 편집 보존과 현재 상태 대조를 시험했다. P45는 기존 자동 실행을 고정 계산 경로로 바꾼 합성 시험이다. 다음 AXZ-P48은 누락·순서 변경·손상된 단계에서 조회가 예외 또는 잘못된 완료로 끝나는지 점검하고, 이어서 실제 연속 처리에서 선택적 재계산 비용을 비교한다. 사용자 PC와 실제 GPU·모델은 사용하지 않았다. 19:56 KST까지 진행 중이다.

## 2026-12-30 17:39 KST · AXZ-P34~40 업무 기준과 비용 재측정

[최근 실험](reports/52713564707/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P35에서 [자료 포함 검토기](docs/AXI_REVIEW_TRIAL.md)를 확인했다. P36~38에서 예시만으로 규칙을 결정할 때 생기는 오판을 확인하고 유한 범위 제한을 시험했다. P39의 과대 추정된 직접 비용을 P40에서 고쳤다. 다음 AXZ-P41은 실제 저장된 계산식의 판본 변경·철회와 입력 범위의 연결을 시험한다. 19:56 KST까지 연구 중이다.

## 2026-12-30 17:32 KST · AXZ-P28~33 독립 검토기

[최근 실험](reports/52712442967/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

단일 Python [검토기와 예제](docs/AXI_REVIEW_TRIAL.md)를 개발 브랜치에 추가했다. P28의 입력 오류 8건 수정, 세 정산 구현별 192건 확인, P32의 기존 경로와 470건 출력 일치, P33의 두 호스트 줄바꿈 대조까지 마쳤다. 다음 AXZ-P34는 조건 없는 수정안에서 실제로 필요한 필드가 데이터에 있는지 확인하고, 열 대응이 불명확할 때 사용자에게 묻는 경로와 검산을 비교한다. 모델·4GB·독립 검증은 미실행이다. 19:56 KST까지 연구 중이다.

## 2026-12-30 17:25 KST · AXZ-P20~27 요청 판정과 수정안 연결

[최근 실험](reports/52711402905/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P20~27에서 단어 단서와 유사도 직접 결정의 오판을 확인했다. 문장 전체를 구분하는 제한 문법이 새 216건에서 오확정 없이 24건을 처리했다. 미인식 정상 표현 24건은 보류했다. 다음 AXZ-P28은 읽기 전용 CLI의 예상 밖 입력과 과잉 보류, 파일·네트워크 부수 효과를 검증한다. 이후 고정된 한 함수 이외의 사례로 확장한다. 19:56 KST까지 연구 중이다.

## 2026-12-30 17:17 KST · AXZ-P16~19 검토 흐름 확인

[최근 실험](reports/52710126693/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P16은 동일 내용 8건의 교차 승인 56건을 차단했다. [P17 오프라인 검토 화면](reports/52709826930/windows.html)은 한글 합성 함수의 전후 128건을 재실행한 결과다. P18~19는 대기·손상·충돌을 구분하고 이력을 보존했다. 실제 브라우저 시각 검수와 독립 검증은 미실행이다. 다음 AXZ-P20은 한국어 요청부터 검토 사본까지 새 사례를 분리해 오판·과잉 보류를 비교한다. 19:56 KST까지 진행한다.

## 2026-12-30 17:12 KST · AXZ-P11~15 통합과 재시도 근거

[최근 실험](reports/52709398669/summary.md) · [방법과 실패 이력](docs/AXI_METHOD_LAB.md)

P11의 실제 관찰→B 24건→복원 사본 연결과 P12~14의 단일 함수 구조 전이·128건 수정 전후 검증·한국어 검토를 통과했다. P15에서 승인과 취소가 겹치면 첫 확정이 유지된다. 다음 AXZ-P16은 별도 작업의 같은 내용에 이전 검토 지문이 재사용되는지 시험하고, 이미 확정된 반대 결정과 중복 요청을 구분한다. 이후 사용자가 보는 한 화면에 수정·실패·복구 증거를 연결한다. 19:56 KST까지 연구 중이며 MVP와 main은 고정했다.

## 2026-12-30 17:05 KST · AXZ-P10 방법 비교 중간 기준

[측정 결과](reports/52708286256/summary.md) · [전체 설계](docs/AXI_METHOD_LAB.md). 공개 정산은 직접 계산이 두 환경 모두 6회 전승이다. 지정 파일, 판본 검증, 승인 요건은 유지한다. [P09 중단 시험](reports/52708147847/summary.md)은 별도 사본 재시작만 검증했다. 다음 AXZ-P11은 A의 실제 관찰에서 B의 사본 검토까지 한 실행으로 연결하고 승인·취소·중단을 비교한다. 실모델·독립 검수·4GB 실기는 미실행이다. 19:56 KST까지 연구 진행 중이다.

## 2026-12-30 17:03 KST · 복구 실험 주의

[AXZ-P08](reports/52708002830/summary.md)에서 두 OS 모두 기존 합성 복구가 확인 직후의 편집 2건을 덮어썼다. 사용자 파일에는 사용하지 않는다. 별도 사본은 편집을 보존했다. [AXZ-P06~07](docs/AXI_METHOD_LAB.md)은 B의 검토 맥락과 실행 사본을 연결했다. 다음 AXZ-P09는 중단 후 복원본을 재검증한다. MVP는 고정했다.

## 2026-12-30 17:00 KST · 3시간 방법 비교 진행 중

[AXZ-P04](reports/52707377089/summary.md) · [AXZ-P05](reports/52707522083/summary.md) · [설계](docs/AXI_METHOD_LAB.md). 자동 선택 관찰 4회도 반대 규칙으로 보이는 오류 2건을 놓쳤다. 최신 정책 대조 시 462조합에서 누락 0건이나 오래된 정책은 2건을 허용했다. 다음 AXZ-P06은 다른 프로젝트의 열 의미와 판본 연결 시험이다. 독립 검수와 실모델은 미실행이다.

## 2026-12-30 16:50 KST · AX ZERO 관찰 비용 비교 종료

[실험 기록](reports/52706211720/summary.md) · 공개 합성 CSV 규칙 확인을 4회에서 3회로 줄이는 후보를 찾았다. Windows와 Ubuntu에서 각각 확장 오류 192건 중 기존 64건, 후보 0건을 놓쳤다. 후보 소진으로 종료했다. 기존 MVP와 배포물은 그대로다. 다음 AXZ-P04는 독립 작성 변형으로 검증하고 실패 시 적용을 보류한다.

## 2026-12-30 KST · DEMO-A 오프라인 MVP

[ZIP 다운로드](https://github.com/hibi89/IL-LABS-VonNeumann/raw/de4d81d1bbf60d0c0b10fc3a036c996a920f65a6/mvp-dist/AXI-MVP.zip) · [사용 안내](MVP.md) · [실험·실패·재검증](reports/52701717516/summary.md)

전체 회귀는 Windows 518건 통과·1건 생략, Ubuntu 442건 통과·77건 생략이다. 실패 0건. [생략 사유](reports/52701717516/skips.json)

후보 `de4d81d1bbf60d0c0b10fc3a036c996a920f65a6`. Windows Server 2022와 Ubuntu 24.04에서 동일한 ZIP을 풀어 두 합성 프로젝트와 보고서 생성을 확인했다. 각 환경 24건 중 정상 18건과 충돌 보류 6건이 기대값과 일치했다. 현재 범위는 합성 MVP까지다. 임의 사용자 프로젝트·실모델·목표 GPU·독립 검수는 미실행이다.

## 2026-12-30 KST · 최종 사용 장면에서 역추적하는 설계 v1.2

**2026-12-30 · [설계 v1.2](docs/ULTIMATE_BLUEPRINT.md)**　다음 개발은 DEMO-A이다. 두 번째 프로젝트의 최종 결과에서 거꾸로 추적해 선택·수정·복구·경험 전이를 한 사본에서 연결한다. APP03-03은 이 시연의 선택 시험이다. 기존 번호와 의존성은 증거 추적과 실제 인수에 사용한다.

설계·인계 문서만 갱신했다. DEMO-A 미실행. 기존 소스와 ZIP의 시험 범위는 유지한다. DEMO-A에서 최초 구현·재작업·재검증 시간을 분리해 추정치를 갱신한다.

## 2026-12-30 KST · AXI 독립 개발 기준 정리

[완성 목표와 검증 순서](docs/ULTIMATE_BLUEPRINT.md) · [현재 작업표](docs/backlog/LOG.md) · [선택 규칙](docs/APP03_PREVIEW.md)

AXI 단독으로 로컬 프로젝트를 수정·검증·복구하는 경로를 우선한다. 외부 플랫폼 통합은 별도 담당 범위이며 공동 시험안은 선택 자료다. 현재 저장소는 [hibi89/IL-LABS-VonNeumann](https://github.com/hibi89/IL-LABS-VonNeumann/tree/dev/axi-v1)이다.

이번 변경은 연구 범위와 문서 정리다. 실행 코드·ZIP·시험 결과에는 변동이 없다. 신규 실험은 수행하지 않았다.

|구분|확인한 범위|
|---|---|
|[후보 소스 5f50050](reports/52134748269/summary.md)|지정한 파일의 적용 불일치·손상·금액 충돌 구분. 임시 빌드로 OS별 공개 24쌍 일치|
|[프로젝트 A 선행 시험](reports/52133390698/summary.md)|준비된 수정안과 중단 후 파일 복구. 낯선 프로젝트의 자율 수정은 미검증|
|최종 인수 전 남은 검증|실모델과 목표 GPU, 네트워크 단절 상태에서 전체 작업 수행, 미지 과제의 비용·품질 비교, 독립 검토|
|다음 작업|APP03-03 동명 후보 선택. 공동 실험이나 외부 제품을 기다리지 않는다.|

## 2026-12-28 01:17 KST · BASE04와 APP03 지정 파일 판정

[실험·실패·회귀](reports/52134748269/summary.md) · [호출 경로와 계획 형식](docs/APP03_PREVIEW.md) · [다음 APP03-03](docs/backlog/APP.md#app03)

후보 5f500501874591bd0e99d529da784ea12eb1177b에서 적용 불일치는 실행 전 HOLD, 손상은 FAILED, 금액 충돌은 결과 객체가 있는 HOLD로 구분했다. 임시 ZIP에서 OS별 공개 24쌍 일치, 전체 검사 Windows 514건 통과·1건 생략, Ubuntu 438건 통과·77건 생략. 기존 고정 ZIP은 그대로다. 두 입력 직렬화 해시는 따로 남겼다. SMAX·실기기·실모델은 별도다. 동명 후보와 공통 미리보기, 작업대 사유 표시를 확인한 뒤 BASE06과 APP04로 연결한다.

## 2026-12-28 00:55 KST · BASE01과 공개 정산 대조, 프로젝트 A 복구 시험

[후보와 24쌍 대조](reports/52133118367/summary.md) · [프로그램 수정·복구](reports/52133390698/summary.md) · [다음 BASE04-01](docs/backlog/BASE.md#base04)

고정 ZIP c2ad53a의 L1·AXNODE 각 24건이 Windows와 Ubuntu에서 일치했다. 반대 키는 파일을 남기지 않았으나 FAILED / ValueError로 기록됐다. APP03에서 실행 전 거절 사유를 보강한다. 합성 프로그램의 고정 수정 전후 D03은 150 → 250, 첫 파일 교체 직후 종료와 두 파일 복귀를 확인했다.

시험 커밋 4b7ebd31b45ad149f38d96d6b921eaecbfa51647 및 fee947b950a6d6d851c159e742aae6bff5035258. 기존 실행 소스·ZIP은 변경하지 않았다. SMAX 소스판과 따로 집계했다. 실제 모델·GPU·범용 프로젝트 격리·최종 인수는 미실행이다. BASE04 → APP03, BASE06 → APP04 순으로 연결한다.

## 2026-12-26 23:17 KST · 향후 개발 작업 분해

**[중단 지점과 다음 작업](docs/backlog/LOG.md) · [9개 분야 전체 작업표](docs/backlog/README.md) · [BASE01-01](docs/backlog/BASE.md#base01)**

기준 커밋 10905d3에서 남은 개발·연구·검증을 75개 묶음과 409개 체크 항목으로 정리했다. 각 묶음에 선행 관계, 환경, S01~20 대응, 기존 파일과 필요한 증거를 연결했다. 새 구현 요청 시 후보별 시험 대상을 분리하고 [공개 입력과 자동·파일 경로 대조](docs/backlog/APP.md#app01)를 준비한다.

문서와 링크만 변경했다. 기존 c2ad53a 소스와 ZIP, 과거 시험 결과는 그대로다. 실기기·실제 모델·독립 평가·휴대 장치는 별도 확인이 필요하다. 계획 수와 초기 시간 범위는 달성률이나 납기 약속으로 사용하지 않는다.

## 2026-12-26 23:03 KST · 기존 Windows 복구 시험 최종 확인

[60분 복구 결과](reports/51951347549/endurance.md) · [완성 설계도](docs/ULTIMATE_BLUEPRINT.md) · [첫 통합 시험](docs/FIRST_MISSION.md)

기존 AXI-ebd2a12.zip의 네 지점 강제 종료·복원과 64주기 검사를 확인했다. 최종 철회 후 예상한 경고 1건과 보류를 확인했다. 이 결과를 AXI-c2ad53a.zip이나 목표 장치에 적용하지 않는다. 다음 개발은 R4 증거 통합과 공개 8개 입력의 두 실행 경로 비교부터 진행한다.

## 2026-12-26 23:00 KST · 최종 목적물 설계와 첫 통합 시험

[완성 설계도](docs/ULTIMATE_BLUEPRINT.md) · [첫 통합 시험](docs/FIRST_MISSION.md) · [공개 사례 8건](docs/settlement_cases.v1.json) · [개발 순서](docs/NEXT_STEPS.md)

[기준 커밋](https://github.com/hibi89/AXI/commit/6249c2fef416d01599e42aeece7b144d2e447053)에서 설계 v1.1과 실제 경로를 대조했다. 개발 코드는 c2ad53abd186beec8141d7f8c8aef42babdf5ae1, 연구용 ZIP은 AXI-c2ad53a.zip으로 유지한다. 프로젝트 수정·복귀, AX ZERO의 검증된 절차 추출, AXNODE의 다른 프로젝트 적용, 미지 과제 채점 분리와 4GB 인수 순서를 정했다.

설계 검산에서 공개 입력 8건 × 3가지 형태의 기대값이 모두 일치했다. 정상 18건, 업무상 충돌 보류 6건이다. 두 실행 경로의 비교 48회와 P01~P10은 신규 시험 계획이다. 이번 변경에서는 코드 실행이나 기능 구현을 재개하지 않았다. 다음 개발 시 R4 증거 통합과 공개 사례의 두 경로 대조부터 진행한다. 독립 평가, 실제 로컬 모델과 목표 PC 시험은 미확인 상태다.

## 2026-12-26 22:50 KST · 12월 26일 개발 마감

[마감 보고서](docs/CLOSE_2026-12-26.md) · [연구용 ZIP](packaging/AXI-c2ad53a.zip) · [검사](reports/51955560403/summary.md) · [재개 순서](docs/NEXT_STEPS.md)

windows-2022 513건 통과·1건 생략, ubuntu-24.04 437건 통과·77건 생략. 새 기능 개발 중지. 별도 [장시간 복구 시험](https://github.com/hibi89/AXI/actions/runs/51951347549/job/160623877135)은 집계에서 제외했다. 다음 작업은 원격 결과 확인과 R4 증거 통합이다.

## 2026-12-26 22:49 KST · 사전 대조와 실제 재사용의 범위 일치

[검증 ZIP](packaging/AXI-c2ad53a.zip) · [검사와 한계](reports/51955560403/summary.md)

소스 c2ad53abd186beec8141d7f8c8aef42babdf5ae1, 패키지 9a7c9d20c8f5d7488606e6896a01b35b2ebf089f. windows-2022 513건 통과·1건 생략, ubuntu-24.04 437건 통과·77건 생략. 각 OS의 9가지 조건에서 사전 보류 후 결과가 생기는 경우가 4건에서 0건으로 줄었다.

## 2026-12-26 22:30 KST · 검증 ZIP에서 Windows 휴대 폴더 구성

[검증 ZIP](packaging/AXI-6ada893.zip) · [검사와 한계](reports/51953550425/summary.md)

소스 6ada8937292210f9cba3da149db0ae73e0467286, 패키지 1d0af8d63da48b6f09f8c286657d89b8d71f8ab6. windows-2022 510건 통과·1건 생략, ubuntu-24.04 434건 통과·77건 생략. 두 준비 방식과 세 Windows 호스트에서 프로그램 목록 해시가 같았다. 준비 PC의 Python과 Tk는 필요하다.

## 2026-12-26 22:26 KST · 오프라인 재고 표 중복 제거와 수량 합산

[검증 ZIP](packaging/AXI-54c28bc.zip) · [검사와 한계](reports/51952858411/summary.md)

소스 54c28bcb6af527e6206b5223ea3e5393d55a54d4, 패키지 bca84c13e75377025955d09780b05d85b943cc1d. windows-2022 507건 통과·1건 생략, ubuntu-24.04 432건 통과·76건 생략. 표 여러 개의 고유 번호와 단위를 명시해야 수량을 합산한다. 같은 번호의 내용이 다르면 보류한다.

## 2026-12-26 22:20 KST · 경험 선택 목록의 읽기 비용 절감

[검증 ZIP](packaging/AXI-f0234d3.zip) · [검사와 한계](reports/51951971799/summary.md)

소스 f0234d3e4c5a6d78f3177d1166d03701edfb38db, 패키지 b5c39871d8541967cd180ad6cd8ed2243a695c2e. ubuntu-24.04 429건 통과·74건 생략, windows-2022 502건 통과·1건 생략. 2400개 합성 버전에서 요약 목록 조회 SQL이 4801개에서 1개로 줄었다. 반환 순서와 내용이 같았다.

## 2026-12-26 22:07 KST · 짧은 대화 요청과 전송 범위 확인

[검증 ZIP](packaging/AXI-2a03b84.zip) · [검사와 한계](reports/51950987890/summary.md)

소스 2a03b843d24261a20a8655cf4529658a6b8ba93a, 패키지 798675a033c9ef4993bd97e21110fbe6f0f36075. windows-2022 499건 통과·1건 생략, ubuntu-24.04 426건 통과·74건 생략. 짧은 문맥은 선택형이다. 합성 대화 12회에서 이전 문답이 더 많이 제외됐다. 실제 모델은 사용하지 않았다.

## 2026-12-26 21:59 KST · 표 조회의 서로 다른 값 보관량 제한

[검증 ZIP](packaging/AXI-ebd2a12.zip) · [검사와 한계](reports/51950215042/summary.md)

소스 ebd2a123e1c230d0eec277d5caf6ca53283f77cd, 패키지 12da45a491bc15c0926bab64e27ef4f850da7cb3. windows-2022 494건 통과·1건 생략, ubuntu-24.04 423건 통과·72건 생략. 두 환경에서 서로 다른 값 299584개를 읽을 때 Python 최고 할당량이 약 79% 줄었다. 7조건의 입력 확인값과 전체 반환 내용이 동일했다.

## 2026-12-26 21:58 KST · Windows 단절 모의 운전 종료

[90분 시험](reports/51940976138/summary.md)에서 이전 AXI-1588002.zip이 다른 폴더의 새 프로세스로 복원한 뒤까지 92회 모두 계산, 승인 후 결과 재사용, 철회 후 재계산을 통과했다. 매회 기본 5개 작업과 정기 감사 20회를 확인했다. 실제 물리 단절과 재부팅은 미실행이다.

## 2026-12-26 21:57 KST · 정적 검토에서 제어 흐름 두 규칙 추가

[검증 ZIP](packaging/AXI-1106d49.zip) · [검사와 한계](reports/51949634088/summary.md)

소스 1106d495958c769f8f99328a13e802b757b5a70c, 패키지 4ac65c5030a9d52166a2e5d6dbea859996ceed7c. windows-2022 491건 통과·1건 생략, ubuntu-24.04 420건 통과·72건 생략. 기존 검토는 유지하고 선택형 흐름 검토에서 40개 합성 예제의 줄과 규칙을 대조했다.

## 2026-12-26 21:45 KST · Windows 설치 수정과 Pocket 및 상한 탐색 통합

[검증 ZIP](packaging/AXI-4872bbd.zip) · [검사와 한계](reports/51948591874/summary.md)

소스 4872bbda618667ab5b590b3f52351dfb98f883a6, 패키지 87b39a2f831763845a7ba3f8e3856fab87b4ec2a. ubuntu-24.04 417건 통과·70건 생략, windows-2022 486건 통과·1건 생략. Windows에서 HTML 포함 ZIP 설치를 복구했다. 기존 두 후보는 사용하지 않는다.

## 2026-12-26 21:32 KST · Windows 설치 차단 확인

[마지막 확인한 설치본](packaging/AXI-0cb76c4.zip) · [Pocket 브라우저 검사](reports/51946956869/summary.md) · [상한 탐색](reports/51948028864/summary.md)

AXI-3c7ee2b.zip과 AXI-c47f5c1.zip은 설치 비권장 시험본이다. Windows에서 [필수 파일 확인 실패](https://github.com/hibi89/AXI/actions/runs/51946956835)가 있었다. 허용 목록을 수정해 재검증 중이다. 표 조회와 AXNODE 파일 확인, 상한 탐색 실험은 설치 성공과 별개다.

## 2026-12-26 21:18 KST · 단일 HTML 표 조회와 AXNODE 사본

[AXI Pocket 1판](https://github.com/hibi89/AXI/blob/73d1f7b8ba5886644a42b720ec8c9d872115b162/packaging/AXI-Pocket.html) · [PC 대조와 화면 시험](reports/51946365966/summary.md) · [AXNODE 이동](reports/51945635837/summary.md)

서버 없이 파일을 선택하는 표 조회 도구를 구현했다. 양쪽 OS에서 Python과 JavaScript의 32개 결과가 같았다. 휴대폰 실측은 미실행이다. 별도 시험에서 재교육한 AXNODE 25개를 내보내 복원한 뒤 새 입력 125개 결과를 대조했다. 사본의 철회는 원본에 전파되지 않았다.

## 2026-12-26 21:17 KST · 합계 구간과 상한을 명시해 25개 규칙 재교육

[검증 ZIP](packaging/AXI-0cb76c4.zip) · [검사와 한계](reports/51945500777/summary.md)

소스 0cb76c45e0a15e3879e49d67e15a20cea065ed5d, 패키지 847cec176a8c07925d4517f80d4aedbce4ff834b. windows-2022 475건 통과·1건 생략, ubuntu-24.04 410건 통과·66건 생략. 상한 13개와 구간 12개에 경계 정보와 예제 한 개를 더 줬다. 두 OS에서 각 125개 추가 입력이 정답과 일치했다.

## 2026-12-26 21:03 KST · 과거 오답 입력 재질문과 잘못된 답 대조

[검증 ZIP](packaging/AXI-e3be818.zip) · [검사와 한계](reports/51944221382/summary.md)

소스 e3be818674cbdb9bb8ef7ecbf3039d0325ca9715, 패키지 71754134fd7df29af96e5143224d8023e44f4364. ubuntu-24.04 407건 통과·64건 생략, windows-2022 470건 통과·1건 생략. 기본 검증 창은 고정하지 않은 실패 입력도 다시 묻는다. 틀린 답을 반복하면 여전히 오답 규칙이 통과할 수 있다.

## 2026-12-26 21:00 KST · 중간점검

[점검표](docs/REVIEW_2100.md) · [확인한 ZIP](packaging/AXI-9814b37.zip) · [남은 순서](docs/NEXT_STEPS.md)

Windows 재접수 수정과 반례 고정, 경험 검색과 명세 대조를 검증했다. 재질문의 전체 회귀와 장기 단절 시험은 별도로 확인한다. 23시 50분까지 개발을 계속한다.

## 2026-12-26 20:59 KST · 오프라인 표 조회와 충돌 보류

[검증 ZIP](packaging/AXI-9814b37.zip) · [검사와 한계](reports/51943696686/summary.md)

소스 9814b371351fb8fe0c851cc37736bc8f3ddaaa2d, 패키지 1c2098ad070ebb53d9bad2b77979aff0f4344ff6. windows-2022 465건 통과·1건 생략, ubuntu-24.04 404건 통과·62건 생략. 정형 조건으로 최대 8개 표를 조회한다. 모델 호출 없이 원문과 일치 행 수를 확인한다.

## 2026-12-26 20:51 KST · 선택한 경험과 작업 명세 대조

[검증 ZIP](packaging/AXI-0ec1800.zip) · [검사와 한계](reports/51942731429/summary.md)

소스 0ec180091da21933491394f4680b0daf1a4c0715, 패키지 3dc8aec0bb752757a3a40e324f383094274b74d0. windows-2022 460건 통과·1건 생략, ubuntu-24.04 401건 통과·60건 생략. 입력과 승인 조건만 검토하고 작업 접수나 계산식 실행을 하지 않는다.

## 2026-12-26 20:44 KST · 한영 경험 검색과 버전 선택

[검증 ZIP](packaging/AXI-181474f.zip) · [검사와 한계](reports/51941830114/summary.md)

소스 181474fb6651aabcdf4c8e43712ede80319c4832, 패키지 c1107d093b98cdd0559626c0ca4ba7fc333aebf9. ubuntu-24.04 398건 통과·58건 생략, windows-2022 455건 통과·1건 생략. 사전 등록한 질의 17개의 버전 집합이 모두 일치했다. 직접 선택하기 전에는 여러 후보 중 하나를 임의로 승인하지 않는다.

## 2026-12-26 20:29 KST · 확인된 반례를 이후 버전의 필수 검사로 지정

[연구용 ZIP](packaging/AXI-1588002.zip) · [패키지 대조](reports/51940508262/summary.md) · [재교육 25과제](reports/51940508306/summary.md)

소스 15880023fbe570b1be35097f9de142ca78559d8a, 시험 3e0570c57cf87080408f830b9a951a6f09f440e6. windows-2022 449건 통과·1건 생략, ubuntu-24.04 394건 통과·56건 생략. 같은 오답 규칙 재교육 시험에서 고정하지 않은 25건은 오답을 반환했고 반례를 고정한 25건은 모두 격리됐다. 고정은 사용자 선택이다. [동시 재접수](reports/51940090233/summary.md) 및 [이동 후 재검증](reports/51940218536/summary.md)도 확인했다. 이전 일시 정리 기록을 보존하며 현재 개발 마감은 23:50 KST다.

## 2026-12-26 20:18 KST · 개발 재개 및 동시 재접수 오류 재현

오늘 한국 시간 23:50까지 클라우드 개발을 재개했다. [첫 측정](https://github.com/hibi89/AXI/actions/runs/51939808376)에서 Windows 동시 요청 30회 중 1회 실패했다. [상세 관찰](https://github.com/hibi89/AXI/actions/runs/51939917807)에서는 1명 30회 중 0회, 4명 90회 중 3회 실패했다. 세 경우 모두 SQLite 보조 파일의 링크 수가 0으로 관측됐다. Ubuntu에서는 두 조건 모두 실패가 없었다.

후보는 같은 프로세스 원장의 접속 전 검사와 연결 종료를 직렬화하고 파일 거부 조건을 유지한다. [측정 기준](docs/RETRY_RACE_V1.md)에 따라 재검사 중이다. 이전 ZIP은 그대로 유지한다.

## 2026-12-26 20:10 KST · 개발 일시 정리

**[현재 상태와 재개 지점](docs/RESUME.md) · [S01~S20 상세 계획](docs/NEXT_STEPS.md) · [실험 색인](docs/EXPERIMENT_INDEX.md)**

현재 요청에 따라 기능 개발을 멈추고 인계한다. 이전 기록의 자동 계속 지시와 당시의 다음 작업은 이력이다. 재개 요청을 받으면 dev/axi-v1의 최신 HEAD부터 확인한다.

- [검증 ZIP](packaging/AXI-314404f.zip)은 상한 지정 버전이다. [패키지 검사](reports/51937094363/summary.md)는 Windows 441건 통과·1건 생략, Ubuntu 388건 통과·54건 생략이다.
- [마지막 기능 소스](https://github.com/hibi89/AXI/commit/a0525b25c32be0280d412744f761c3ac86dece79)는 [오답 재발 25건](reports/51938330662/summary.md)에 대응해 반례 고정을 추가했다. 이 기능은 위 ZIP에 없다. [전체 검사](reports/51938532709/summary.md)는 Ubuntu 389건 통과·55건 생략, Windows 442건 통과·1건 오류·1건 생략이다.
- **재개 첫 과제**는 Windows test_serialized의 unsafe database 오류 재현과 수정이다. 그 뒤 반례 고정 전후와 새 ZIP을 검증한다. 실제 모델·목표 GPU·물리 USB·모바일·독립 감사와 최종 인수는 미완료다.

---

## 2026-12-26 20:00 KST · 결과 상한을 지정한 합계 규칙 재교육

[연구용 ZIP](packaging/AXI-314404f.zip) · [패키지 대조](reports/51937094363/summary.md) · [56과제 비교](reports/51937094464/summary.md)

소스 314404f0688dd8d38a3e818a5d7e395114cbb717, 시험 efa08640e562361bbf62d98c6b4c9c2236352c0b. ubuntu-24.04 388건 통과·54건 생략, windows-2022 441건 통과·1건 생략. 상한을 아는 합성 과제에 한해 56건 모두 새 입력에서 정답을 재현했다. 상한 자동 발견과 구간별 예외는 별도 과제다. 21시 인수 대조 전에는 잘못된 버전의 재사용과 승인 경로를 계속 점검한다.

## 2026-12-26 19:44 KST · AX ZERO에 사용자 예외 사례 추가

[연구용 ZIP](packaging/AXI-2529018.zip) · [검사 결과](reports/51935390775/summary.md) · [실험과 한계](reports/51934784762/summary.md)

소스 252901859b0e3b92090fe1d57e7490183eea2e13, 패키지 2d38e6c7d19b1db6dcf09f04a1c72d4a43fafba4. ubuntu-24.04 384건 통과·52건 생략, windows-2022 435건 통과·1건 생략. 경험 관리 → 정답 입력의 아래 세 칸은 선택 사항이다. 사용자에게 알려진 예외를 검증할 수 있다. 모르는 예외를 스스로 발견하지는 않는다. 다음은 21시 인수 대조와 자동 재사용의 적용 범위 확인이다.

## 2026-12-26 19:37 KST · AX ZERO 질문 선택과 Windows 메뉴 수정

[최종 보고서](reports/51934682003/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51934682003) · [Python 3.11 ZIP](packaging/AXI-caa863f.zip) · [검증 한계](reports/51933354829/summary.md)

소스 caa863ffdcd17ecfb1da6c7877e3b3e192443cba, 패키지와 시험 7ffd0bfc6c7f9aa67c08a383f7482a492dfeeef9. ubuntu-24.04 381건 통과·50건 생략, windows-2022 430건 통과·1건 생략. 새 입력에서 같은 답을 반복하지 않을 질문을 먼저 제시한다. 문법 안의 마지막 288조건은 모두 확정했다. 문법 밖 예외 13조건에서는 기존 네 건 검증으로 10조건의 오답을 놓쳤다. 다음은 적용 범위와 예외 검증, [21시 인수 대조](docs/ACCEPTANCE_QUEUE.md)다. 기본 점검은 GPU를 조회하지 않는다.

## 2026-12-26 19:07 KST · Windows 2022 → 2025 → 2022 클라우드 사본 검증

[기록](reports/51932305015/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51932305015) · [휴대 폴더](docs/offline/PORTABLE.md)

시험 4098dc68597055ab6bfd2a4b7be3adcd06d187dc. 독립된 표준 실행기 세 대에서 동일한 휴대 폴더를 각각 생성했다. 첫 실행기의 합성 스냅샷을 다른 두 실행기에서 복원했다. 두 번째가 보낸 경고로 세 번째에서 오답을 재현하고 승인해 격리했다. 세 단계 모두 성공했다. 실행 환경 자체를 전송하지 않았다. 다음은 [장치별 VRAM 점검](docs/offline/gpu-probe-v1.md)과 [인수 작업표](docs/ACCEPTANCE_QUEUE.md) 대조다.

## 2026-12-26 19:04 KST · Windows 휴대 폴더 이동과 실행 전 대조

[실험 결과](reports/51931241537/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51931241537) · [사용법](docs/offline/PORTABLE.md) · [일반 Python ZIP](packaging/AXI-daffce3.zip)

최종 시험 81d77dbcaefef66d6a40830451d6c45d7f36408d. windows-2022 415건 통과·1건 생략, ubuntu-24.04 370건 통과·46건 생략. 표준 Windows 실행기에서 Python 3.11.9 및 Tk를 넣은 개인용 폴더를 만들어 이동했다. 실행 전 PowerShell로 파일 1642개를 대조하고 이동한 폴더에서 기본 다섯 과제와 SQLite, Tk를 확인했다. 일반 ZIP에는 런타임이 없다. 실제 USB·별도 PC·재부팅·모델·GPU 및 [최종 인수](docs/ACCEPTANCE_QUEUE.md)는 별도다.

## 2026-12-26 19:01 KST · 오프라인 사본의 재검증 실패 대조

[실험 기록](reports/51930991262/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51930991262) · [Python 3.11 ZIP](packaging/AXI-daffce3.zip)

소스 daffce3027c23aedfed3122cc5c9544de8d8e5ea, 패키지 2413417cbede490ab7c89e1c2b778c24f45ef89f. windows-2022 413건 통과·1건 생략, ubuntu-24.04 370건 통과·44건 생략. 재검증에서 격리된 계산 규칙의 경고 파일을 저장하고 다른 사본에서 같은 오류를 재현한 뒤 현지 승인으로 격리한다. 승인하지 않은 제3의 사본은 그대로다. 다음은 [휴대 폴더의 원래 경로 의존성 시험](docs/offline/portable-folder-v1.md) 및 [21시 인수 항목 점검](docs/ACCEPTANCE_QUEUE.md)이다.

## 2026-12-26 18:49 KST · 예제로 가르치기·별도 정답 입력·AXNODE 이동 후 재검증

[시험 결과](reports/51929794160/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51929794160) · [Python 3.11 연구용 ZIP](packaging/AXI-59cc7a2.zip)

소스 59cc7a2e89d19ab93910f64364fb0892c743c9a6, 패키지 2d916a09ddb45b5fa0c5b88cfdbbdd48f7920b88, 최종 시험 03191f3227fe18f3dd30f3d0b43388c1ac6ab306. ubuntu-24.04 367건 통과·42건 생략, windows-2022 408건 통과·1건 생략. 작업공간 → 규칙 가르치기에서 합성 예제를 입력하고 제안을 승인하면 초안이 선택된다. 경험 관리 → 정답 입력에서 검증한 JSON은 .axi/checks에 남는다. 파일 검증과 별도 승격 후 AXNODE로 내보낸 시험에서 새 두 입력의 결과 0과 27을 확인했다. 별도 정답 입력으로 검증한 사본의 복원과 재검증도 확인했다. 계산식 12종에 대한 구분 질문과 고정 예제 추가를 비교했다. 기본 점검에 RAM과 디스크가 추가됐고 Windows에서 호스트 이름 조회로 막히던 문제를 수정했다. VRAM과 대상 장치 인수는 미측정이다. [남은 검증](docs/ACCEPTANCE_QUEUE.md)을 21시 중간점검에서 대조한다.

## 2026-12-26 18:24 KST · AX ZERO 방식으로 찾은 계산식을 AXNODE로 옮겨 실행

[실험 기록](reports/51927033111/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51927033111) · [Python 3.11 ZIP](packaging/AXI-7f1c6e3.zip)

소스 7f1c6e3b0f0326db5d274ed36a952918c2c65d78, 패키지와 시험 2e58151b81facd1915de6629c6b4af202f6af060. windows-2022 390건 통과·1건 생략, ubuntu-24.04 355건 통과·36건 생략. experience induce가 제한된 계산식 12개를 대조한다. 세 훈련 예제로 후보를 찾고 네 검증 예제와 별도 승격을 거친 뒤 각 실행기에서 새 장바구니 12개를 세 경로로 검증했다. 첫 실행 비용 중복도 수정했다. 다음은 [작업대 자원 점검](docs/offline/resources-v1.md)이다. 실모델, 실제 GTX 1050 Ti, 물리적 망 분리와 USB, 독립 감사는 미확인이다. [인수 작업표](docs/ACCEPTANCE_QUEUE.md)를 기준으로 2026-12-26 21:00 KST 중간점검 후에도 개발한다.

## 2026-12-26 18:03 KST · S05·S07·S17 · 모델을 호출하지 못한 과제의 집계 수정

[실험 기록](reports/51924940884/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51924940884) · [Python 3.11 ZIP](packaging/AXI-2a1d8fc.zip)

소스 2a1d8fc02620eeda4e97dc335f9b8e8b32691e31, 패키지와 시험 64e22d74adc58215af0dde703187c79d9bf58720. windows-2022 381건 통과·1건 생략, ubuntu-24.04 346건 통과·36건 생략. 생성 전 보류한 Backend40 240건이 기존에는 모두 실패로 집계됐다. 수정본은 분모를 유지하고 미실행으로 분류한다. 이미 시도한 뒤 재시도만 보류하면 실패와 사용량을 보존한다. 다음은 [AX ZERO 방식과 AXNODE 대조](docs/AXZERO_AXNODE_TRIAL.md) 및 [작업대 자원 점검](docs/offline/resources-v1.md)이다. 실제 모델, GTX 1050 Ti, 망 분리 재부팅, USB 실기기, 독립 감사는 남아 있다. [최종 인수 작업표](docs/ACCEPTANCE_QUEUE.md)에 따라 2026-12-26 21:00 KST 중간점검 후에도 개발한다.

## 2026-12-26 17:54 KST · S05 · 서로 다른 AXI 프로세스의 동시 생성 요청 제한

[실험 기록](reports/51923951224/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51923951224) · [Python 3.11 ZIP](packaging/AXI-7177d3b.zip)

소스 7177d3b8339c3e64befd4ed54aacc3ff12cd2cc9, 패키지와 시험 61a6e0468be59a413977520b374915a709d0d09f. windows-2022 378건 통과·1건 생략, ubuntu-24.04 343건 통과·36건 생략. 합성 서버에서 동시 생성 요청 최고치가 2건에서 1건으로 줄었다. 보류 후 재시도와 승인된 AXNODE의 독립 실행을 확인했다. 다음은 [생성 전 보류와 모델 오답의 구분](docs/offline/model-accounting-v1.md)이다. 실제 모델, GTX 1050 Ti, 망 분리 재부팅, USB 실기기, 독립 감사는 남아 있다. [최종 인수 작업표](docs/ACCEPTANCE_QUEUE.md)에 따라 2026-12-26 21:00 KST 중간점검 후에도 개발한다.

## 2026-12-26 17:41 KST · 작업공간 메뉴에서 두 백업의 승인 충돌 확인

[측정 기록](reports/51922627280/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51922627280) · [Python 3.11 ZIP](packaging/AXI-ac705e8.zip)

소스 ac705e8d5d1c1464a6b40550c6b9ce0bc35ef595, 패키지와 시험 1eb1d66130ebbaedbf16daf065c19bfe94024701. ubuntu-24.04 338건 통과·36건 생략, windows-2022 373건 통과·1건 생략. Windows에서 작업공간 → 두 백업 비교를 호출했다. 소스와 압축본의 9가지 상태가 일치했다. 다음은 [다중 프로세스의 모델 요청 동시성 대조](docs/offline/model-concurrency-v1.md)다. 실제 모델, GTX 1050 Ti, 망 분리 재부팅, USB 실기기, 독립 감사는 남아 있다.

## 2026-12-26 17:30 KST · 두 오프라인 백업에서 독립된 작업과 철회 충돌 찾기

[측정 기록](reports/51921281062/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51921281062) · [Python 3.11 ZIP](packaging/AXI-df42144.zip)

소스 df42144dcfd2e830bb09772467932eb4b6543598, 패키지와 시험 0700f35dbf322961a01625bd4e28c127eeb4df76. ubuntu-24.04 337건 통과·36건 생략, windows-2022 372건 통과·1건 생략. snapshot compare는 각 백업의 확인값을 따로 대조하고 원장 사본에서 작업과 승인 차이를 집계한다. 두 백업이 다르면 HOLD이며 자동 병합하지 않는다. 다음은 Windows 작업공간 메뉴에서 이 비교를 실행하고 방향을 한글로 표시하는 작업이다. 실제 모델, GTX 1050 Ti, 망 분리 재부팅, USB 실기기, 독립 감사는 남아 있다.

## 2026-12-26 17:17 KST · 오프라인 복원 두 번에 걸친 정산 실행과 승인 철회

[통합 시험](reports/51919916075/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51919916075) · [연구용 ZIP](packaging/AXI-2bec5e5.zip)

e868c6e175a62b63848ed47e39befd608e1c42a2 · ubuntu-24.04 335건 통과·36건 생략, windows-2022 370건 통과·1건 생략. 첫 복원 뒤 정산 결과를 재현했다. 철회 뒤 새로 만든 백업은 이전 권한 확인값으로 복원되지 않았고 정상 복원 후에도 철회 상태를 유지했다. 다음 검증 대상은 서비스가 끊긴 동안 별개로 작업한 두 사본의 차이다. 실제 로컬 모델과 GPU, 망 분리 재부팅, USB 실기기, 독립 검수는 미확인이다.

## 2026-12-26 17:09 KST · S12·S13·S17·S20 · 승인 대조와 실행의 파일 읽기 비용

[Python 3.11 ZIP](packaging/AXI-2bec5e5.zip) · [측정 결과](reports/51919247026/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51919247026)

소스 2bec5e522cdf093d1f42ac2b65085d1465787ab1, 패키지 및 시험 ce6c01b12c8e4be0e86b4f24020e07e28aa69da2. ubuntu-24.04 334건 통과·36건 생략, windows-2022 369건 통과·1건 생략. 승인 대조와 실행에서 590바이트 정산 노드와 272바이트 부속 파일에 각각 실제 길이만큼 읽기를 요청했다. 결과 해시와 철회 후 보류가 일치했다. 다음은 [서비스 단절 상태의 통합 작업 시험](docs/offline/continuity-v1.md)이다. 실제 모델, GTX 1050 Ti, 망 분리 재부팅, USB 실기기와 독립 감사는 남아 있다.

## 2026-12-26 16:59 KST · S12·S13·S17·S19·S20 · AXNODE 목차와 본문의 분할 읽기

[Python 3.11 ZIP](packaging/AXI-2e673f8.zip) · [메모리·시간 측정](reports/51918028459/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51918028459)

소스 2e673f8a53772c28b17c09c228e9a6095c16d27e, 패키지 및 시험 2b0f1e1e8925b43796a16f892c0471b021c42146. ubuntu-24.04 330건 통과·36건 생략, windows-2022 365건 통과·1건 생략. 33,554,875바이트 합성 파일에서 목차 조회는 441바이트를 읽고 전체 검증은 최대 256 KiB씩 한 번 읽었다. 다음은 [상한과 실제 파일 크기에 따른 할당 시험](docs/offline/bounded-read-v1.md)이다. 실모델과 GTX 1050 Ti, 물리적 단절과 USB 인수, 독립 감사는 남아 있다.

## 2026-12-26 16:47 KST · S12·S13·S19·S20 · AXNODE 한글 섹터 목차와 본문 해시 대조

[Python 3.11 ZIP](packaging/AXI-3fd86dc.zip) · [한글 검사 예제](docs/offline/examples/hangul.axnode) · [대조 결과](reports/51916805001/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51916805001)

소스 3fd86dcb476ab08ddb6e46ae949717ca1e5ac7d0, 패키지 및 시험 d8a204de617f6dcd5d5814e292f6d4f9d1858774. windows-2022 359건 통과·1건 생략, ubuntu-24.04 325건 통과·35건 생략. 읽기 전용 검사와 작업대에서 완성형 한글 섹터 이름을 지원한다. 기존 실행과 내보내기 규칙은 동일하다. 다음은 [목차와 본문 검사 비용 비교](docs/offline/envelope-stream-v1.md)다. 원본 시제품 실행기 호환성, 실모델과 GTX 1050 Ti, 물리적 단절과 USB 인수, 독립 감사는 남아 있다.

## 2026-12-26 16:34 KST · S18·S19·S20 · 연구 자료와 판정 변화 대조

[Python 3.11 ZIP](packaging/AXI-37935a3.zip) · [검토 결과](reports/51915578259/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51915578259)

소스 37935a30fbdb54e4494d32183819710223eacef6, 패키지 및 시험 51b8c9645194879c4334010de35943e1b8166efd. windows-2022 352건 통과·1건 생략, ubuntu-24.04 319건 통과·34건 생략. 작업공간 메뉴와 명령줄 compare-research에서 두 연구의 자료·날짜·판정 변화를 비교한다. 다음은 [AXNODE 파일 구조 호환 시험](docs/offline/envelope-v1.md)이다. 실제 모델과 GTX 1050 Ti, 물리적 망 분리와 USB 인수, 독립 감사는 남아 있다.

## 2026-12-26 16:21 KST · S18·S19·S20 · 저장된 연구 판정 재검토

[Python 3.11 ZIP](packaging/AXI-2edc239.zip) · [검토 결과](reports/51914339899/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51914339899)

소스 2edc239daa0b37749620615ac1d21ae48242c1f2, 패키지 및 시험 54e659e9e5518ff1cd47d6c3229e9c58bc9def0e. ubuntu-24.04 315건 통과·33건 생략, windows-2022 347건 통과·1건 생략. 작업공간 메뉴의 연구 근거 재검토와 명령줄 review-research에서 원장과 두 원본을 대조한다. 다음은 [자료 변경 전후 판정 대조](docs/offline/research-compare-v1.md)다. 실제 모델과 GTX 1050 Ti, 물리적 망 분리와 USB 인수, 독립 감사는 남아 있다.

## 2026-12-26 16:11 KST · S18·S20 · 오프라인 연구 자료의 적용 조건과 변경 검토

[Python 3.11 ZIP](packaging/AXI-9931538.zip) · [공개 사례 대조](reports/51913192954/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51913192954)

소스 99315384c2cb255b3b440ecd9cdc605f155d1314, 패키지 및 시험 8d2cf00cd62e2cbac4e7bf27bc9638b126c3c296. ubuntu-24.04 309건 통과·32건 생략, windows-2022 340건 통과·1건 생략. 자동 실행 경로에 research.evidence.v2를 추가했다. 적용 조건을 확인하고 현행 유지 또는 변경 검토를 제시하며 설정을 바꾸지 않는다. 공개 합성 사례 17개를 v1과 대조했다. 다음은 [연구 결과의 오프라인 재검토](docs/offline/research-review-v1.md)다. 실제 모델 추론, 실기기 망 분리, GTX 1050 Ti와 USB 인수, 독립 감사는 남아 있다.

## 2026-12-26 16:01 KST · S18·S19·S20 · 동명 문서의 인용과 선택 순서

[Python 3.11 ZIP](packaging/AXI-fd66b97.zip) · [이전 ZIP과 비교](reports/51912129029/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51912129029)

소스 fd66b970ef92870e2f72c9f619ea797fbd28f96f, 패키지 및 시험 66f71afefd37d597b7b765045a44d7909dd4c53f. ubuntu-24.04 305건 통과·32건 생략, windows-2022 336건 통과·1건 생략. 여러 문서에서 일반 문장을 찾을 때 발췌 번호와 문서 선택 순번을 구별한다. 작업대에서 다른 폴더의 문서를 이어 붙일 수 있다. 다음 검사는 [버전과 적용 조건이 있는 오프라인 연구 자료](docs/offline/research-scope-v2.md)다. 실제 모델, 물리적 망 분리, GTX 1050 Ti와 USB 실기기 검사는 남아 있다.

## 2026-12-26 15:52 KST · S12·S16·S20 · 로컬 모델 전송 중단과 원문 유지

[Python 3.11 ZIP](packaging/AXI-ccfabab.zip) · [결함 및 재시험](reports/51911194685/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51911194685)

소스 ccfabab9a3f089dc14f8401f53c7d736dbb6fc1d, 패키지 및 시험 0dd46e534049181cbda4f1172ca391bdc5d11ea6. windows-2022 332건 통과·1건 생략, ubuntu-24.04 302건 통과·31건 생략. 모델 서버가 예고한 길이보다 짧은 응답을 보내면 읽을 수 있는 JSON이라도 초안으로 채택하지 않는다. 자료가 있으면 원문과 위치, 입력 확인값을 유지하고 없으면 HOLD로 보류한다. 다음은 서로 다른 폴더에서 이름이 같은 문서의 인용 위치를 구별하는 시험이다. 실제 모델 추론, 외부망을 차단한 재부팅, GTX 1050 Ti 4GB와 USB 실기기 인수는 남아 있다.

## 2026-12-26 15:41 KST · S09·S12·S13·S14·S16·S20 · 연결된 계산의 재사용 범위

[시험 결과](reports/51909893339/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51909893339) · [Windows용 Python 3.11 ZIP](packaging/AXI-bd40bb7.zip)

시험 커밋 11f381fe48cb64a3e4e30138ff11d2237553104e. windows-2022 328건 통과·1건 생략, ubuntu-24.04 298건 통과·31건 생략. 승인 교체 후 원래 버전으로 복귀한 노드와 그 결과에 의존하는 단계만 다시 계산했다. 세 경우 모두 최종 값은 38이고 모델 호출은 0건이었다. 결과 저장 직전과 강제 종료 후 재개 시에도 변경된 승인으로 작업을 이어가지 않았다. 다음에는 외부 연결 없이 로컬 모델이 중단될 때 출처 확인과 원문 열람이 계속 가능한지 확인한다. 실기기 인수와 실제 모델 품질 평가는 별도다.

## 2026-12-26 15:41 KST · S09·S12·S13·S14·S16·S20 · 실행 중 AXNODE 승인 교체 및 복귀

[Windows용 Python 3.11 ZIP](packaging/AXI-bd40bb7.zip) · [결함과 재검사](reports/51909726018/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51909726018)

소스 bd40bb721d1ff0eaa8d929852e6f954e97d89597, ZIP 7a51f66b8739ab514842408d598e45dbf5c2965b, 최종 시험 a1730548c70cc64430d48b1d77d1f619318c67f1. windows-2022 325건 통과·1건 생략, ubuntu-24.04 295건 통과·31건 생략. 실행 중 승인 순번이 달라진 정산과 장바구니 작업은 결과를 쓰기 전에 보류한다. 중단한 실행의 승인 순번을 알 수 없는 구버전 기록은 재개를 보류하므로 새 작업으로 접수해야 한다. 다음 검사는 여러 노드를 연결한 작업에서 승인 변경이 후속 계산에 미치는 영향이다. 물리적 망 분리, 실제 모델, GTX 1050 Ti 및 USB 실기기 검사는 남아 있다.

## 2026-12-26 15:24 KST · S12·S13·S16·S17·S20 · AXNODE 승인 조회 원장 연결 재사용

[Windows용 Python 3.11 ZIP](packaging/AXI-a55352b.zip) · [최초 비교](reports/51907288337/summary.md) · [재검증](reports/51908235504/summary.md) · [Actions](https://github.com/hibi89/AXI/actions/runs/51908235504)

소스 a55352bd63fcad22b767946bc7e8496c893b2faa, ZIP 및 시험 2eadc0186ede1b12c72f24f5f1a51debc511a845. windows-2022 320건 통과·1건 생략, ubuntu-24.04 290건 통과·31건 생략. 정산과 장바구니 계산의 명시적 파일 실행에서 원장 연결을 각각 5회에서 3회, 4회에서 2회로 줄였다. 추가 반복 8개 조합 중 후보 중앙값이 더 긴 경우는 0개, 사전 기준을 벗어난 경우는 0개다. 실제 모델과 GTX 1050 Ti 성능은 측정하지 않았다.

다음은 [승인 이력 변경 시험](docs/offline/activation-change-v1.md)이다. 실제 망 차단과 재부팅, 복수 기기와 USB, 독립 검수 및 사용자 인수가 남았다. 아래는 이전 기록이다.

## 2026-12-26 15:07 KST · S09·S12·S13·S19·S20 · AXNODE 실행 전 대조와 승인 복원 후 재현

[Windows용 Python 3.11 ZIP](packaging/AXI-fef6b19.zip) · [사용법](docs/offline/READINESS.md) · [시험 기록](reports/51906594146/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51906594146)

소스 fef6b197860bea641fa3cb85009d81e39d1a2af8, ZIP과 시험 cec984a39625bcc24171b13da315918cde322b63. ubuntu-24.04 287건 통과·31건 생략, windows-2022 317건 통과·1건 생략. 작업공간 메뉴의 AXNODE 승인 대조와 node preflight로 현재 활성 버전과 파일 쌍을 확인한다. 복원 후 합성 정산과 장바구니 계산을 각각 모델 없이 재현했다. 점검 통과 직후 권한을 철회하면 실제 실행을 보류했다.

승인 상태는 현재 로컬 원장 기준이다. 별도 기기에서 발생한 철회, 실물 USB 및 다른 PC, 모델 실측과 GTX 1050 Ti, 실제 망 분리 재부팅, 독립 검수는 미확인이다. 다음은 [승인 이력 대조 비용 실험](docs/offline/activation-cost-v1.md)이다. 아래는 이전 기록이다.

## 2026-12-26 14:57 KST · S05·S19·S20 · 승인한 백업 복사와 강제 종료 복구

[Windows용 Python 3.11 ZIP](packaging/AXI-1028b53.zip) · [사용법](docs/offline/READINESS.md) · [실험 기록](reports/51905504071/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51905504071)

소스 1028b5372b6abacee31b5ae6dcc8e69377ea2ca3, ZIP 및 시험 24037f3ff6d33a45b5e96b7dec18de6c9e0da466. ubuntu-24.04 280건 통과·30건 생략, windows-2022 309건 통과·1건 생략. 작업공간 메뉴의 백업 복사 또는 snapshot copy를 사용한다. 세 시점에 복사 프로세스를 강제 종료하고 이전 정상 사본과 새로 재시도한 사본을 각각 복원했다. 중단된 임시 사본은 자동으로 삭제하거나 복원하지 않는다.

같은 호스팅 실행기에서 합성 파일을 시험했다. 사본은 평문이다. 실제 USB 분리와 전원 차단, 여러 PC와 스마트폰, 실모델, GTX 1050 Ti, 망 분리 재부팅과 독립 검수는 미검증이다. 다음은 [이동한 AXNODE 실행 전 대조](docs/offline/node-preflight-v1.md) 구현이다. 아래는 이전 기록이다.

## 2026-12-26 14:48 KST · S05·S19·S20 · 오프라인 복원과 왕복 이동 전 원본 변경 검사

[Windows용 Python 3.11 ZIP](packaging/AXI-6ce4908.zip) · [절차](docs/offline/READINESS.md) · [시험 기록](reports/51904548130/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51904548130)

소스 6ce4908bdeb32dcfe69904531b60000f41afcb1f, ZIP과 시험 d4995a5eda682cd7ad887597ca699fbf6d692f87. ubuntu-24.04 273건 통과·29건 생략, windows-2022 302건 통과. snapshot departure-check는 출발 때 별도 보관한 evidence와 authority를 원래 폴더에서 대조한다. 새 작업 접수로 원장만 바뀌어도 보류한다. 기존 폴더를 보존하고 새 위치에서 복귀 작업 기록을 확인했다. 공개 합성 자료로 같은 실행기의 폴더 이동을 시험했다.

실제 USB와 복수 PC, 암호화 저장, 스마트폰, 로컬 모델과 목표 GPU, 망 분리 재부팅 및 독립 검수는 미검증이다. 다음은 이동 중 복사가 끊겼을 때 마지막 검증본을 보존하고 다시 복사하는 시험이다. 아래는 이전 기록이다.

## 2026-12-26 14:38 KST · S05·S19·S20 · 단절 대비 통합 점검

[Windows용 Python 3.11 ZIP](packaging/AXI-1c5f2cf.zip) · [사용법](docs/offline/READINESS.md) · [시험 기록](reports/51903438361/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51903438361)

소스 1c5f2cf734ded83b45212923b8c7f7a4bb9fb1d5, ZIP과 시험 6fd543ded554a3ba525e426ce3d3dc33a0ec7a5a. ubuntu-24.04 268건 통과·29건 생략, windows-2022 297건 통과. 로컬 대화 창의 통합 점검 또는 kit-check에서 기본 작업과 화면, SQLite, 모델 응답을 구분한다. 모델을 지정하면 같은 확인값으로 최대 일곱 번 생성한다. 모의 환경에서 출처 오답과 대조 실패는 보류했고 두 시험 사이 모델이 바뀌면 두 요청에서 멈췄다.

실제 로컬 모델, 목표 GPU, 물리적 외부망 차단과 재부팅, USB 실기기, 독립 검수는 미완료다. 다음은 다른 폴더로 옮긴 뒤 오프라인 작업과 복원 절차를 재검증하는 [휴대성 시험](docs/offline/carry-v1.md)이다. 아래는 이전 기록이다.

## 2026-12-26 14:27 KST · S05·S19·S20 · 설치된 로컬 모델 조회 및 선택

[Windows용 Python 3.11 ZIP](packaging/AXI-2499ce2.zip) · [사용법](docs/offline/READINESS.md) · [시험 기록](reports/51902524088/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51902524088)

소스 2499ce2729b7bc236fe66a195e49ee17486837ba, ZIP과 시험 f17f0c245560d9c8cbf81db48da229f639c6b616. ubuntu-24.04 263건 통과·28건 생략, windows-2022 291건 통과. 로컬 대화의 설치 목록 조회 또는 local-models로 후보를 확인한다. 선택한 모델의 확인값이 달라지면 질문을 보내기 전 중단한다. Windows 창에서 조회 실패 직후 이전 선택이 비워지고 작성 중인 질문이 유지되는지 확인했다. 모의 서버를 사용했다.

다음은 통신 단절 전 준비 상태를 확인하기 위한 실행기와 로컬 모델의 [통합 점검](docs/offline/kit-v1.md) 구현이다. 로컬 모델 실측, 목표 GPU, 망 분리 재부팅, 물리 USB와 독립 검수는 남아 있다. 아래는 이전 기록이다.

## 2026-12-26 14:19 KST · S05·S19·S20 · 독립된 한국어 대화 두 건과 문맥 없는 대조 질문

[Windows용 Python 3.11 ZIP](packaging/AXI-ecf9f31.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51901574236/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51901574236)

소스 ecf9f31324e1f427126a72087a46f3f2bfa8517b, ZIP과 시험 a2b7004a3875117f8b5c611ded80cca3b56f431c. ubuntu-24.04 259건 통과·27건 생략, windows-2022 286건 통과. 로컬 대화 창의 대화 점검 또는 chat-check --model MODEL_ID로 최대 다섯 번의 생성 요청을 보낸다. 대조, 정답, 요청한 문맥 수, 모델 변경과 중단을 따로 기록한다. 두 환경의 모의 시험에서 문맥 없이도 지정 이름을 말한 경우에는 4개를 모두 맞혀도 보류했다. 사용자 대화는 점검에 넣지 않는다.

로컬 모델이 설치된 승인 환경에서 실제 대화와 사용자 과제의 성공률을 측정해야 한다. 모의 결과만 확보했다. 다음은 [설치 모델 확인 절차](docs/offline/inventory-v1.md)에 따른 명시적 목록 조회 구현이다. 목표 GPU, 망 분리 재부팅, 물리 USB와 독립 검수도 남았다. 아래는 이전 기록이다.

## 2026-12-26 14:02 KST · S05·S19·S20 · 로컬 대화와 세션별 기록 지우기

[Windows용 Python 3.11 ZIP](packaging/AXI-766b55e.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51899851116/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51899851116)

소스 766b55e656acc51e003852ec158f3076fb52e3c9, ZIP과 시험 a87d8e20e3159136cb5eacc937e735d5aaf8fce9. windows-2022 282건 통과, ubuntu-24.04 255건 통과·27건 생략. 작업대에서 로컬 대화를 열거나 chat --model MODEL_ID를 사용한다. 사용자가 시작한 세션에서 최근 8쌍 이내를 길이 한도에 맞춰 전송한다. 실패한 질문과 답은 제외한다. 다른 세션과 문서 질문은 독립적이다. 두 환경에서 모의 요청의 문답 수는 첫 요청 0쌍, 두 번째 1쌍, 지운 뒤 0쌍이었다.

다음은 설치된 로컬 모델이 후속 질문에 실제로 답할 수 있는지 별도로 점검하는 경로다. 실제 모델 생성과 한국어 대화 품질, 물리적 망 분리, 목표 GPU와 실물 USB 및 독립 검수는 미실시다. 아래는 이전 기록이다.

## 2026-12-26 13:53 KST · S18·S19·S20 · 문서 이동과 질문 근거 재확인

[Windows용 Python 3.11 ZIP](packaging/AXI-69a696f.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51898898185/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51898898185)

소스 69a696f91c10bae707fbe7e64271cde1f75e34e8, ZIP 23c526aa62f73396a539be15fb3b305ded0136bc, 최종 시험 cfbadafc1c38cdae09dca41a1b5007ca7bc89737. windows-2022 276건 통과, ubuntu-24.04 250건 통과·26건 생략. 작업대의 오프라인 질문에서 문서 확인값을 따로 보관한 뒤 근거 재확인으로 입력이 그대로인지 대조한다. 명령행은 ask --recheck를 쓴다. 같은 내용을 옮긴 파일은 통과했고 원문을 바꾸거나 파일 순서 또는 질문이 달라진 경우에는 답을 보류했다. 사용자가 보관한 확인값은 입력 내용만 대조하며 작성자나 답변을 인증하지 않는다.

다음은 로컬 모델을 이용한 여러 차례의 질문에서 맥락을 명시적으로 이어 가고 지우는 기능이다. 실제 모델, 물리적 망 분리, 목표 GPU와 물리 USB, 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 13:41 KST · S18·S19·S20 · 한국어 문서 항목 대조와 충돌 보류

[Windows용 Python 3.11 ZIP](packaging/AXI-aef2b69.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51897613969/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51897613969)

소스 aef2b693737f49633355a4bab4b7aeb3fdf61fcf, ZIP과 시험 49df46a5cf9fe0a909731fdd49d1d1151ad4cd14. windows-2022 270건 통과, ubuntu-24.04 245건 통과·25건 생략. 오프라인 질문에서 항목명이 정확히 맞고 값이 하나면 모델 없이 값과 원문 위치를 표시한다. 서로 다른 값이 보이거나 항목명이 일부만 일치하면 확정하지 않는다. 공개 12개 사례를 이전 ZIP과 같은 조건에서 비교했다. 새 ZIP은 모델 미지정과 모의 응답 경로에서 모두 12개를 통과했다.

이 기능은 한 줄에 한 항목을 적은 자료에 맞췄다. 일반 문장이나 임의 표의 의미 충돌은 검증하지 않는다. 다음은 사용자가 보관한 여러 문서에서 같은 항목을 찾을 때 출처와 변경 내용을 재확인할 수 있는 절차다. 실제 모델 추론, 물리적 망 분리, 대상 GPU와 USB 실기기 및 독립 검수는 미실시다. 아래는 이전 기록이다.

## 2026-12-26 13:30 KST · S05·S18·S19·S20 · 단절 대비 기본 작업 및 선택적 로컬 생성 점검

[Windows용 Python 3.11 ZIP](packaging/AXI-ab7a809.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51896547495/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51896547495)

소스 ab7a8099f0a0cae4585f41f620c7d8dc62d625c7, ZIP과 시험 269475b634c42c61afd12ca273c9cb3a3facd5f2. ubuntu-24.04 241건 통과·24건 생략, windows-2022 265건 통과. 작업대의 오프라인 질문에서 단절 대비 점검을 누르거나 offline-check로 다섯 가지 기본 기능을 확인한다. 모델 ID를 명시해야 동일한 로컬 모델로 두 개의 합성 질문을 검사한다. [단절 전 점검 절차](docs/offline/READINESS.md)를 갱신했다. 두 환경에서 기본 검사 5개씩 통과했다. 모델 생성은 모의 시험에 한정했다.

실제 모델이 설치된 승인 환경에서 생성 확인이 필요하다. 다음은 오프라인 문서에서 질문의 핵심 조건이 빠지거나 여러 근거가 충돌한 경우 단정적인 답이 만들어지는지 확인하는 일이다. 재부팅 후 망 분리, 목표 GPU, 실물 USB와 독립 검수도 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 13:21 KST · S05·S18·S19·S20 · 서비스 단절 중 한국어 질문과 로컬 작업

[Windows용 Python 3.11 ZIP](packaging/AXI-da59b01.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51895525993/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51895525993)

소스 da59b013022467a6c1ca6b6a2281b9cc1658cb6c, ZIP과 시험 d0ccb1cb66401c55f20966f55fe221e027792466. windows-2022 262건 통과, ubuntu-24.04 238건 통과·24건 생략. 작업대 상단 오프라인 질문 또는 ask에서 모델 없이 선택한 문서의 원문과 위치를 찾을 수 있다. 로컬 모델을 지정하면 질문과 관련 발췌를 로컬 Ollama에만 보낸다. 답변은 초안으로 표시한다. 모델 연결이 끊겨도 원문을 유지한다. 새 Python 프로세스 8개에서 외부 주소로 향하는 감시 대상 통신 시도는 0건이었다. [단절 전 점검](docs/offline/READINESS.md)과 [기본 인수 조건](docs/offline/ACCEPTANCE.md)를 참고한다.

기본 인수는 진행 중이다. 모델과 Python은 ZIP에 포함되지 않는다. 실제 모델 한국어 생성과 재부팅 후 완전한 망 분리 시험, GTX 1050 Ti 실측과 물리 USB 인수는 미실시다. 다음은 단절 전 로컬 실행 준비 상태를 실제 개별 작업으로 확인하는 점검 도구다. 아래는 이전 기록이다.

## 2026-12-26 13:13 KST · S16·S19·S20 · 재검증 파일로 두 차례 연속 교정

[Windows용 Python 3.11 ZIP](packaging/AXI-ff15cc5.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51894536026/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51894536026)

소스 ff15cc52ee1cc674e190df243d0195d7c85fdeac, ZIP과 시험 785dc587f193225c4aaa3be6da14e37c40037d48. windows-2022 257건 통과, ubuntu-24.04 234건 통과·23건 생략. 별도 오답 실행 ID가 없어도 최초 검증 파일과 격리 당시 재검증 전체 파일을 대조해 수정 후보를 찾는다. 공개 계산식 하나에서 서로 다른 입력 6개를 비교해 최초 2개, 1차 4개, 2차 6개를 맞혔다. 최종 자동 실행의 모델 호출은 0회였다. 새 초안과 승격에는 각각 승인이 필요하다.

백업을 새 폴더에 복원한 뒤에는 이전 승인값이 거절됐고 새 승인으로 완료했다. [네 분야의 개별 판정과 처리 시간](reports/51894536026/domains.md)도 집계했다. [서비스 중단 기본 인수 조건](docs/offline/ACCEPTANCE.md)을 우선한다. 모델 없이 한국어 자료를 찾고 로컬 모델로 질문하는 경로를 분리해 검증한다. 실제 모델 품질, 목표 GPU 실측, 물리 USB 인수와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 13:02 KST · S16·S19·S20 · 자동 수정 후보의 조건 분기 검증

[Windows용 Python 3.11 ZIP](packaging/AXI-100372a.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51893498877/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51893498877)

소스 100372a1f47af544a50158d60ecf3988e78d51c0, ZIP과 시험 76298d4c185da404bc52d2ab53ed72f6f9b08df6. windows-2022 254건 통과, ubuntu-24.04 232건 통과·22건 생략. 7개 공개 합성 문제의 평가 입력 33개에서 기존 식 10개, 수정식 33개가 정답이었다. 별도의 복수 결함 실험에서 양수 입력만으로는 잡히지 않던 오답을 재현했다. 자동 수정 후보의 조건식에 미실행 분기가 있으면 초안을 보존하고 빠진 분기 수를 알린다. 음수 검사 하나를 더하자 불완전한 후보는 격리되고 정상 후보는 통과했다.

다음은 이전 검증 묶음에서 재발한 결함의 수정 이력과 여러 차례 교정한 버전 간 회귀를 점검하는 일이다. 실제 모델 추론 품질, GTX 1050 Ti 실측, 물리 USB 이동과 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 12:50 KST · S16·S19·S20 · 계산식 한 곳을 고쳐 반례를 해결하는 실험

[Windows용 Python 3.11 ZIP](packaging/AXI-b6705f0.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51892338716/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51892338716)

소스 b6705f0ca8bc56548228abbf6cdd9572870fdac8, ZIP과 시험 ce25607e3dce9f4257939fa635a2d1157992b745. windows-2022 241건 통과, ubuntu-24.04 219건 통과·22건 생략. 공개 합성 문제 2개에서 원래 식과 수정식의 승격 후 비교 결과는 각각 0/6과 6/6이었다. 반례와 기존 검사를 함께 만족하는 유일한 후보만 제안한다. 저장과 승격에는 각각 승인이 필요하다. 후보가 없거나 여러 개면 보류한다.

다음은 탐색 한도와 복수 결함에 대한 보류 동작, 더 다양한 식에서의 재발률을 확인하는 일이다. 실제 모델 성능, 목표 GPU, 물리 USB와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 12:41 KST · S09·S11·S16·S19·S20 · 완료된 오답의 격리와 수정본 검증

[Windows용 Python 3.11 ZIP](packaging/AXI-02386f4.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51891330085/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51891330085)

소스 02386f49dc6376028ab8697faea50e9fd7f37bef, ZIP과 시험 f2842b8dadf6d1386633ece1a26f42d09ba05b67. windows-2022 235건 통과, ubuntu-24.04 214건 통과·21건 생략. 완료된 자동 계산 또는 확인된 재사용 결과를 독립 정답과 대조한다. 오답을 재현한 뒤 사용자가 승인하면 해당 버전을 격리한다. 이후 후보는 그 반례를 포함한 검증을 통과해야 한다. 별도 정답 파일과 실행 ID를 보관해야 하며 입력·정답 원문을 격리 이력에 복사하지 않는다.

다음은 반례를 바탕으로 기존 후보 중 회귀 검사를 통과할 가능성이 있는 계산식을 비교하는 기능이다. 이번 수정식은 시험에서 제공했다. 자동 수정 생성, 실제 모델 성능, 목표 GPU, 물리 USB와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 12:32 KST · S11·S16·S17·S20 · 재접수 전 입력 검사

[Windows용 Python 3.11 ZIP](packaging/AXI-62578c8.zip) · [사용법](packaging/OFFLINE.md) · [진단 결과](reports/51890351980/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51890351980)

소스 62578c8754fb8484efb854b65c992737dd0a1669, ZIP과 시험 cd105169b36c5b5a39505330c97094af5723b239. windows-2022 229건 통과, ubuntu-24.04 209건 통과·20건 생략. 기존 승인 조회가 허용한 공개 입력 14개 중 6개에서 실행 오류가 났다. retry-held가 같은 6개를 보류했다. 나머지 8개를 재접수해 예상값과 대조했다. 실행 가능한 오답은 입력 검사만으로 검출할 수 없다.

다음은 승인 계산식의 알려진 반례와 연산 실패를 구분하고 새 버전의 회귀 시험에 반영하는 경로를 확인하는 일이다. 실제 모델과 미지 과제 성능, 목표 GPU, 실물 USB와 독립 검수는 미검증이다. 아래는 이전 기록이다.

## 2026-12-26 12:23 KST · S03·S11·S16·S19·S20 · 보류 작업의 승인 경로 재확인

[Windows용 Python 3.11 ZIP](packaging/AXI-c266460.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51889354393/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51889354393)

소스 c26646017beb57de5757a34a42ddd5029d9eb7b1, ZIP과 시험 441685b963432c958f539c56497eab5173c34679. ubuntu-24.04 203건 통과·20건 생략, windows-2022 223건 통과. 자동 변환이 보류된 뒤 승인된 계산식 또는 확인한 동일 결과가 생겼을 때 보류 재확인 메뉴나 retry-held로 다시 접수한다. 원본을 변경하지 않고 승인된 경로를 고정한다. 합성 입력에서 가격 세 개의 합계에 할인을 적용해 118을 얻었고 재접수된 작업은 모델 호출 0건이었다.

다음은 승인 계산식의 적용 범위를 점검하고 변경된 입력에서 실행할 수 없는 계산을 재접수 전에 걸러내는 시험이다. 실제 모델과 비공개 일반화, 실물 USB, 목표 GPU와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 12:14 KST · S03·S18·S19·S20 · 분야별 실행 현황과 보류 사유

[Windows용 Python 3.11 ZIP](packaging/AXI-d3faab2.zip) · [사용법](packaging/OFFLINE.md) · [시험 기록](reports/51888455513/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51888455513)

소스 d3faab2344ef327a4df4d61331e61cf66938c067, ZIP과 시험 3ffe8e28764a57570ec8e087990718613b592101. ubuntu-24.04 197건 통과·19건 생략, windows-2022 216건 통과. 작업대의 실행 현황과 CLI activity에서 페이지별 분야 집계와 개별 작업 상태를 확인한다. 검증할 수 없는 작업은 완료 집계와 분리한다. 완료 건수로 정답률을 추정하지 않는다.

다음은 모델을 사용할 수 없는 환경에서도 보류된 작업의 조건을 다시 확인하고 사용자가 선택한 작업만 재접수하는 경로다. 실제 모델, 비공개 문제 일반화, 목표 GPU, 물리 USB, 시각 검수와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 12:05 KST · S18·S19·S20 · 표 출력과 Python 정적 검토 비교

[Windows용 Python 3.11 ZIP](packaging/AXI-8e89a86.zip) · [사용법](packaging/OFFLINE.md) · [실험 기록](reports/51887530092/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51887530092)

소스 8e89a86ea42d024aec3943b41e05cf53af650575, ZIP 3caf0ebacf97cba07b18f9fcc24928b90e337904, 최종 시험 426638392a374e30b07b7711b63eb9fee6358d7d. windows-2022 210건 통과, ubuntu-24.04 192건 통과·18건 생략. 공개 표 40건과 Python v2 검토 40건이 양쪽에서 모두 기대와 일치했다. 동일 입력에서 기존 두 규칙은 지적 32개 중 12개, 새 다섯 규칙은 32개를 찾아냈다. 일반 코드 검토 정확도는 미확인이다.

다음은 서로 다른 분야의 결과를 작업대에서 비교하고 실패와 보류를 구분해 점검하는 기능이다. 실제 모델 비교, 비공개 미지 시험, 목표 GPU와 물리 USB, 시각·독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:52 KST · S18·S19·S20 · 후속 업무 접수와 주문 이벤트 처리 40건

[Windows용 Python 3.11 ZIP](packaging/AXI-0893795.zip) · [시험 기준](docs/workflow40/v1/README.md) · [실험 결과](reports/51886250474/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51886250474)

시험 코드 617b8a6f9f2cac388dd017ead2521a6a1a5ea3d9. ubuntu-24.04 188건 통과·16건 생략, windows-2022 204건 통과. append-workflow와 작업대의 업무 이벤트 추가로 완료된 기록에 후속 묶음을 접수할 수 있다. 동일한 묶음은 기존 작업을 가리키며 서로 다른 묶음은 한 번에 하나만 접수된다. 두 환경에서 각각 정상 16건과 잘못된 입력 24건이 기대와 일치했다. 새 ZIP 복원 후 같은 묶음을 다시 보냈을 때 기존 작업을 찾았다.

다음은 S18의 표 출력과 코드 검토 분야에서 입력별 기준을 고정하고 회귀 시험을 확장하는 일이다. 누적 명세는 65,536바이트까지다. 실제 외부 주문, 모델, 목표 GPU, 실물 USB와 독립 검수는 미검증이다. 아래는 이전 기록이다.

## 2026-12-26 11:44 KST · S18 · 오프라인 출처 자료 판정 40건

[Windows용 Python 3.11 ZIP](packaging/AXI-9d525c2.zip) · [시험 기준](docs/research40/v1/README.md) · [실험 결과](reports/51885339595/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51885339595)

시험 코드 3d30b4413f93972cd3cb4c32e6eda446bdb6e3d0. ubuntu-24.04 183건 통과·15건 생략, windows-2022 198건 통과. 새 시험 한 건에서 각 운영체제에 대해 자료 판정 40개를 실행했다. 정상 9개, 보류 10개, 오류 입력 거절 21개가 모두 기대와 일치했다. 공개 합성 자료의 규칙 검사이며 실제 모델 호출과 온라인 검증은 없었다.

다음은 S18의 업무 이벤트 처리 시험에서 중복 적용, 순서 위반과 취소 후 상태 변경을 분리해 평가하는 일이다. 실제 모델, 비공개 일반화, 목표 GPU와 물리 USB, 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:40 KST · 최초 접수 기록 대조와 결과 누락 검사

[Python 3.11 ZIP](packaging/AXI-9d525c2.zip) · [사용법](packaging/OFFLINE.md) · [실험 기록](reports/51884942547/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51884942547)

S02·S03·S11·S16·S18·S20. 소스 9d525c22056f11da5f8ef360d8dbe55ec5918d4f, 패키지와 시험 5c0f503c9a4ef7bd90f970595593712a6df4fa3e. ubuntu-24.04 182건 통과·15건 생략, windows-2022 197건 통과. 정상 정산 실행 후 다른 과제의 명세와 해시를 함께 교체했다. 바뀐 과제는 실행 전 거부됐고 audit에서 해당 과제만 submission_mismatch로 보고했다. 복원 도중 강제 종료 회귀 시험도 포함했다.

다음은 S18 분야별 과제 확장이다. 먼저 날짜와 출처가 있는 오프라인 연구 과제의 개발·검증·분리 시험군을 고정한다. 실제 모델, 목표 GPU, 실물 USB와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:36 KST · 복원 중 강제 종료와 재시도

[Python 3.11 ZIP](packaging/AXI-db8f532.zip) · [사용법](packaging/OFFLINE.md) · [실험 기록](reports/51884488323/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51884488323)

S03·S14·S19·S20. 소스 db8f53285b720e4a35c90ab09422975f6c008d5e, 패키지와 시험 ce3abe0a0b1f7640c2cbb0b2d4a16b57b3e637d9. ubuntu-24.04 177건 통과·15건 생략, windows-2022 192건 통과. 복원용 폴더에 새 위치를 등록하고 검사한 뒤 대상이 없을 때만 이동한다. 복사와 등록 중 중단된 경우 같은 백업으로 재시도했고 이동 직후 중단된 경우 대기 중인 작업을 완료했다.

다음은 과제 명세와 최초 접수 기록, 완료 영수증과 결과물 사이의 불일치 검출 시험이다. 전원 손실, USB 분리, 실제 모델·목표 GPU와 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:29 KST · 중단된 작업의 백업과 새 폴더 복원

[Python 3.11 ZIP](packaging/AXI-0b1b5c1.zip) · [사용법](packaging/OFFLINE.md) · [실험 기록](reports/51883761980/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51883761980)

S03·S14·S19·S20. 소스 0b1b5c1b24efef67c9a18c7a7bea6bde5ec94a0d, 패키지와 시험 16469d94aa6d9f8863894a36fbc087ef43427591. windows-2022 188건 통과, ubuntu-24.04 173건 통과·15건 생략. 합성 계산 도중 프로세스를 종료하고 백업했다. 추가 파일이 있는 사본은 거부했고 원래 내용으로 복원한 뒤 저장된 첫 단계를 불러와 결과 22를 얻었다.

다음 시험은 복원 과정 자체가 중단됐을 때의 재시도와 잔여 파일 처리다. 실제 USB와 다른 기기 간 이동, 모델 성능, 목표 GPU 및 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:19 KST · 장기 실행 기록과 중간값 저장

[Python 3.11 ZIP](packaging/AXI-7cdffd2.zip) · [사용법](packaging/OFFLINE.md) · [측정 결과](reports/51882645540/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51882645540)

S03·S14·S19·S20. 소스 7cdffd2b9597d44996adf4a59041a7f261571e40, 보관 3e1f51a297517057cbf60e0e8352dce159cc5319. Windows Server 2022 181건 통과, Ubuntu 24.04 167건 통과·14건 생략. 작업대와 queue 명령은 한 번에 50건씩 조회한다. audit의 pipeline_storage에서 연결 계산의 중간값 크기와 공유 개수를 확인할 수 있다. 이전 인라인 기록은 그대로 읽는다.

다음은 장기 누적된 저장소를 외부 원본 목록과 대조해 사본 이동 전후의 누락·손상을 점검하는 시험이다. 실제 모델과 목표 GPU, 실물 이동 장치, 장시간 운전 및 독립 검수는 미확인이다. 아래는 이전 기록이다.

## 2026-12-26 11:08 KST · 강제 종료된 연결 작업 복구

[Python 3.11 ZIP](packaging/AXI-7d29308.zip) · [복구 명령과 작업대](packaging/OFFLINE.md) · [강제 종료 실험](reports/51881524055/summary.md) · [GitHub Actions](https://github.com/hibi89/AXI/actions/runs/51881524055)

S03·S14·S19·S20. 소스 7d293081178f13bb02abb72a3a3aa8fc55268f26, ZIP 보관 3762f81258663e6aabc9c364f12a2cf3c9b7996e, 최종 시험 7a119cebaae02927e238a924feb624922420201f. Windows Server 2022 174건 통과, Ubuntu 24.04 161건 통과·13건 생략. 작업대의 계산식 연결 → 중단된 연결 작업 복구 또는 run ID --resume-pipeline으로 진행 상태를 대조한다. 이 버전으로 시작한 순수 연결 작업에 한정한다.

사본의 권한을 다시 대조하고 중단된 연결 작업을 복원했다. 다음은 실행 기록의 장기 누적에 따른 조회 비용과 저장 공간 관리 시험이다. 물리적 기기 이동, 실제 모델, 목표 GPU, 장시간 운전 및 독립 검수는 미검증이다. 아래는 이전 기록이다.

## 2026-12-26 10:59 KST · 승인된 계산식 연결과 영향 추적

[Python 3.11 연구용 ZIP](packaging/AXI-67d19b5.zip) · [실행 예제](packaging/OFFLINE.md) · [측정과 결함 기록](reports/51880548935/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51880548935)

S11·S14·S16·S17·S18·S19·S20. 소스 67d19b52f6a03b40b30c3618920b0625412c26cc, ZIP 보관 847eec82769c53bab8b557b716982bb217196665. Windows Server 2022에서 168건 통과, Ubuntu 24.04에서 156건 통과·12건 생략. 작업대의 계산식 연결 메뉴와 prepare-pipeline 명령으로 활성 변환의 버전을 고정한 새 명세를 만든다. 완료한 단계의 중간값을 이력과 대조하며 이전 버전의 영향 확인은 연결된 하위 단계까지 비교한다.

다음은 연결 작업이 중단될 때 승인과 진행 상태를 다시 확인한 뒤 안전하게 이어가는 시험이다. 실제 모델과 목표 GPU, 물리적 USB와 휴대폰 연동, 장시간 운전 및 독립 검수는 미검증이다. 아래는 이전 기록이다.

## 2026-12-26 10:49 KST · 경험 재검증과 이전 결과 추적

[Python 3.11 연구용 ZIP](packaging/AXI-1cda05a.zip) · [사용법](packaging/OFFLINE.md) · [반례 실험](reports/51879569619/summary.md) · [자동 검사](https://github.com/hibi89/AXI/actions/runs/51879569619)

S09·S11·S16·S18·S19·S20. 소스 1cda05a26cbcb3fdaf3603a9ef1075acb2d3e79c, ZIP 보관 d063cdb6db116d9d1a7a79d5b85ee6f99fd34138. Windows Server 2022 159건 통과, Ubuntu 24.04 148건 통과·11건 생략. 경험 관리의 재검증으로 최초 검증 쌍과 새 사례를 대조한다. 실패하면 활성 버전을 격리하고 같은 계약의 다음 승격에서 반례 검증을 요구한다. 영향 확인에서 이전 출력을 수정본과 비교한다.

실제 모델과 목표 GPU, 장시간 운전, 물리적 이동 장치, 미지 평가와 독립 검수는 미확인이다. 다음은 여러 기능을 연결한 그래프에서 변경된 의존성의 영향 범위와 선택적 재계산을 검증하는 것이다. 아래는 이전 기록이다.

## 2026-12-26 10:39 KST · 실행 기록 검증과 재사용 비용

[Python 3.11 연구용 ZIP](packaging/AXI-66679b2.zip) · [사용법](packaging/OFFLINE.md) · [비용 비교](reports/51878519934/summary.md) · [최종 자동 검사](https://github.com/hibi89/AXI/actions/runs/51878519934)

S09·S11·S17·S20. 소스 66679b2e5200df1438c218a71662d73505befee7, ZIP 보관 33169bf809368840e09f8e397f592e359df5d2f4. Windows Server 2022에서 149건 통과, Ubuntu 24.04에서 139건 통과·10건 생략. Backend40은 run_id와 evidence를 실행 직후 따로 보관한다. inspect-benchmark로 시험 순서와 집계를 재검사할 수 있다. 경험 관리의 costs.lifecycle에 버전별 등록 비용과 시간 측정 범위를 표시한다.

실제 모델과 목표 GPU, 장시간 운전, 실물 이동 장치, 비공개 평가와 독립 검수는 미검증이다. 다음은 반복 검증에서 독립된 추가 사례를 적용하고 오래된 결과를 차단하는 과정과 그 비용을 검증하는 것이다. 아래는 이전 기록이다.

## 2026-12-26 10:32 KST · 모델 고정과 과제별 비교

[Python 3.11 연구용 ZIP](packaging/AXI-f223acf.zip) · [운영 절차](packaging/OFFLINE.md) · [비교표와 근거](reports/51877577274/summary.md) · [자동 시험](https://github.com/hibi89/AXI/actions/runs/51877577274)

S05·S17·S20. 소스 f223acf88f6d9aa05bf6e8eeceae15897b463722, ZIP 보관 85bf000ca78207f4f63224ed0f3f5a35de55dfa7. Windows Server 2022에서 143건 통과, Ubuntu 24.04에서 133건 통과·10건 생략. doctor --model ID의 model_pin으로 다음 실행에서도 모델을 지정한다. 서버의 생성 전후 모델 정보와 응답 이름을 확인한다. Backend40 모델 비교 보고서 paired_vs_B0에 과제별 정오 변화와 실패 포함 비용을 추가했다.

공개 합성 입력과 모의 응답만 사용했다. 실제 모델, GTX 1050 Ti, 실물 USB, 비공개 과제, 장시간 운전과 독립 검수는 미검증이다. 다음은 저장한 비교 기록의 무결성 확인과 재집계, 경험 등록·검증 비용을 포함한 누적 측정이다. 아래는 이전 기록이다.

## 2026-12-26 10:22 KST · 결과 재사용과 계산식 비용

[연구용 ZIP](packaging/AXI-e5bd051.zip) · [사용법](packaging/OFFLINE.md) · [측정 결과](reports/51876647973/summary.md) · [회귀 시험](https://github.com/hibi89/AXI/actions/runs/51876647973)

승격한 순수 계산식의 자동 실행 결과를 별도 정답과 대조해 기한부로 승인할 수 있다. 같은 조건에서만 결과를 재사용하며 철회하면 다시 계산한다. 목록과 사전을 만들 때 앞부분을 매번 검사하던 비용을 줄였다.

Windows Server 2022에서 134건 통과, Ubuntu 24.04에서 124건 통과·10건 생략. ZIP을 풀어 명령행에서 계산 → 승인 → 재사용 → 철회 → 재계산을 확인했다. Python 3.11이 필요하다. 실제 모델, GTX 1050 Ti 4GB, 장시간 운전, USB 및 휴대폰 연동, 비공개 과제와 독립 검수는 미확인이다.

## 2026-12-26 10:14 KST · 자동 실행 경로

[연구용 ZIP](packaging/AXI-20e2fd5.zip) · [사용법](packaging/OFFLINE.md) · [이전 원장과 사본 복원](docs/COLD_RESTORE.md) · [경로 비교와 원시 기록](reports/51875724721/summary.md)

소스 20e2fd5e2b8ed6e5c7e0026b5dcd48e4dacc8674, 보관 3ef8d873e046631772fa0944b22396c5995ddcca. 작업대 기본 실행과 CLI의 run ID --auto는 정산 규칙 또는 승인된 계산식을 우선한다. 공개 정산 40건은 자동 실행에서 생성 요청 0회로 모의 어댑터와 같은 결과를 냈다. 실제 모델 성능과 비용 절감은 미검증이다.

Windows Server 2022 123건 통과. Ubuntu 24.04 114건 통과·9건 생략. 실제 로컬 모델과 목표 GPU, 장시간 운전, 비공개 미지 과제 및 독립 검수는 미실시다.

## 2026-12-26 10:08 KST · 입력 규모별 정산 비용과 체크포인트 복사

[연구용 ZIP](packaging/AXI-494f34e.zip) · [사용법](packaging/OFFLINE.md) · [복원](docs/COLD_RESTORE.md) · [비교 실험과 원시 기록](reports/51875056182/summary.md)

소스 494f34e6fac469fe8ec625a037e4e27de3c301d2, 보관 28a60b53fa757f917e53161b3c87ef53431e3e54. Windows Server 2022 117건 통과. Ubuntu 24.04 108건 통과·9건 생략. Python 3.11 필요. 승인된 동일 그래프 전체를 재사용할 때만 저장을 묶는다. 합성 정산 3·50·500행 모두 직접 계산 중앙값이 더 짧았다. 실제 모델 호출 절감과 목표 하드웨어 성능은 미검증이다.

## 2026-12-26 10:03 KST · 이동한 작업공간의 권한 확인

[연구용 ZIP](packaging/AXI-755c1fe.zip) · [사용법](packaging/OFFLINE.md) · [복원 절차](docs/COLD_RESTORE.md) · [검증 기록](reports/51874551724/summary.md)

소스 755c1fe879e7fd09f2a634e7de938afaeef532cd, 보관 d8cc818b4f7af3c3735d184931d9393c4731f459. Windows Server 2022 113건 통과. Ubuntu 24.04 104건 통과·9건 생략. Python 3.11이 필요하다. 기존 원장 사용자는 신뢰하는 원본에서만 작업공간 메뉴의 구버전 원본 등록을 수행한다. 사본은 별도 보관한 최신 확인값과 사용자 승인이 필요하다. 옛 확인값과 해당 시점의 사본만으로는 이후 철회를 감지할 수 없다.

## 2026-12-26 09:57 KST · 모델 고정과 복원

[연구용 ZIP](packaging/AXI-43c37f8.zip) · [기본 사용법](packaging/OFFLINE.md) · [복원 절차](docs/COLD_RESTORE.md) · [검증 보고서](reports/51873967880/summary.md)

소스 43c37f86c496e849adb5394abf8620ea4f52d54b, 보관 0cd6c018be10fdef7c77265598620ba9e4b89229, 회귀 시험 70534c9cdfbac43bbb7ad80edf5a460e834e3bed. Windows Server 2022 106건 통과, Ubuntu 24.04 99건 통과·7건 생략. Python 3.11 필요. 실제 모델 추론, 목표 장치, 외부망 차단 후 재부팅, 장시간 운전, USB와 다른 기기에서의 복원, 독립 검수는 미실시다.

## 2026-12-26 09:49 KST · 설치 모델 확인과 오프라인 분야 도구

[연구용 ZIP](packaging/AXI-deb8a0c.zip) · [실행 방법](packaging/OFFLINE.md) · [모델 검사와 S01–S20 검증 범위](reports/51873074595/summary.md)

소스 deb8a0caf8df6ee3937b8dd0abad23c5a3d5d41f, 보관 0c1b4e5aa02076402974739aea50e7be0c9b5f62. Python 3.11 필요. 모델 설치 목록과 재시도 시점의 동일성을 확인한다. 로컬 서버에서 제공한 메타데이터에 의존한다. 모델 추론과 목표 하드웨어 성능은 미검증이다.

[Windows Server 2022](https://github.com/hibi89/AXI/actions/runs/51873074595/job/160374623500) 97건 통과. [Ubuntu 24.04](https://github.com/hibi89/AXI/actions/runs/51873074595/job/160374623865) 91건 통과, 데스크톱 4건과 PowerShell 2건 생략. 두 환경 모두 실제 서버 확인은 unavailable, 추론은 NOT_RUN이었다. 임시 모의 서버 시험은 양쪽에서 통과했다.

## 2026-12-26 09:46 KST · 네 분야 회귀 시험과 표 저장

[연구용 ZIP](packaging/AXI-a03d73b.zip) · [실행 방법](packaging/OFFLINE.md) · [수정 전후](reports/51872671384/summary.md)

소스 a03d73bd836da0e6863b0d9dd5cf17004d874878, 보관 bd7498605a53ac8ff5b2e320833e1dc2781791d0. Windows 91건 통과, Linux 85건 통과·6건 생략. Python 3.11 필요. 합성 규칙 시험이며 모델 성능, Windows 11, GTX 1050 Ti, 장시간 운전, 비공개 평가, 독립 검수는 미실시다.

## 2026-12-26 09:39 KST · 버전별 비용과 단계 복원

[비용 조회 ZIP](packaging/AXI-d63cde5.zip) · [사용법](packaging/OFFLINE.md) · [실험 보고서](reports/51871972310/summary.md)

소스 d63cde5780f2611466611745b125eff39e7b1ab4, 압축본 521218344ec23b363a62626f85d4da822eea7617. Windows Server 2022에서 84건 통과, Ubuntu 24.04에서 79건 통과·5건 생략. 이 결과는 합성 자료와 Python 3.11 환경에 한정된다. 실제 모델, GTX 1050 Ti, Windows 11, 장시간 운전, 비공개 미지 평가, 독립 검수는 미실시다.

Windows 정산 20쌍에서 직접 계산 중앙값 43.029 ms, 노드 재사용 106.684 ms였다. 양쪽 모두 모델 호출이 없어 호출 절약은 관측하지 않았다. 자료와 절차 네 조합의 결과 및 철회 거절, 강제 종료 후 첫 단계 복원을 확인했다.

## 2026-12-26 09:31 KST · 격리 진단과 복구 시험

[연구용 ZIP](packaging/AXI-4889ac6.zip) · [실행 방법](packaging/OFFLINE.md) · [원시 수치와 CI](reports/51871014745/summary.md)

소스 4889ac6e41239534733352be3c54459f157c6d68, 보관 331d9e204bf44c33ee9fb567cc731f5e157031cc. Windows 80건 통과, Linux 75건 통과와 5건 생략. Python 3.11이 필요하다. 실제 로컬 모델, 목표 GPU, 8시간 연속 운전, 비공개 미지 과제와 독립 검수는 미실시다.

S16 승격 중 비정상 종료 복구와 S19–20 기본 기록 이동 및 진단 재개를 검증했다. Windows 단일 표본에서 재사용 129.0 ms, 원래 계산 100.7 ms였다. 성능 우위는 입증되지 않았다.

# 2026-12-26 09:23 KST · Windows 작업대와 검증된 계산식

[연구용 ZIP](packaging/AXI-40b3507.zip) · [사용법](packaging/OFFLINE.md) · [시험 근거](reports/51870137700/summary.md)

S06–S17에서 합성 JSON 변환의 신규 계산식을 장바구니 과제로 검증했다. 사용자가 제공한 계산식과 모의 모델을 구분한다. 승인된 개발 경험만 Backend40 B2–B5에 연결했다. 실제 모델과 비공개 미지 평가는 미실시다.

S19의 [소스 40b3507](https://github.com/hibi89/AXI/actions/runs/51870137700)에서 화면 작업을 별도 스레드로 분리했다. 합성 명세 열기, 실행 중 일시정지·취소, 경험 검증·승격·내보내기·승인 철회 버튼을 Windows에서 시험했다. 직접 화면 디자인 평가 및 모델 대기 시간 검증은 미실시다.

S20 압축본은 180,922바이트, SHA-256 `4e1ae525c9557bdbac7f40260f4576a1f05fbfe01740c043cc80966e88885177`이다. [보관본 d55f776](https://github.com/hibi89/AXI/actions/runs/51870283882)을 새 디렉터리에 풀고 별도 설치 없이 실행해 검증된 계산식으로 새 입력의 결과 83을 얻었다. 전체 Windows 72건 통과, Linux 67건 통과·5건 환경상 생략. 실제 모델 및 GTX 1050 Ti, 비공개 미지 과제, 독립 검수는 미완료다.

# 2026-12-25 18:28 KST · 백엔드 과제와 부분 계산

[현재 ZIP](packaging/AXI-613f82d.zip) · [백엔드 보고서](reports/51762485751/summary.md) · [연결 비용과 원시 측정](reports/51762819994/summary.md)

- S06–S08. dc0801549fe24385c4fd789ee21127d9a48bd0e0에서 40개 요청과 95개 검사를 고정했다. 506c206d6633320ea8cbd6c027a1719bf0913266에서 모델에 요구와 변수명만 전달하는 B0/B1 경로 및 기준식 검사를 추가했다. 기준식은 두 OS에서 각 285/285 통과했다. 예외·시간 초과·오답도 분모에 남긴다. 공개 회귀 10개는 비공개 미지 과제가 아니다. 전체 루브릭과 독립 채점은 미실시다.
- S14–S16. 47390485e28aa32b2d75dc13f600d6780d42a892에서 완료된 정산 단계만 직접 입력으로 조회한다. 똑같은 입력은 5단계, 금액 변화는 2단계만 재사용하고 환경 변화는 새로 실행했다. 새 출력과 영수증은 요청마다 만든다. 재사용으로 오히려 느렸던 관측을 보고서에 포함했다.
- S17. 613f82decb694f86cb133613af4005469ee69fe3에서 7쌍씩 비교하고 그래프 단위 DB 연결을 선택했다. 중간 결과는 단계마다 커밋한다. Linux Python 3.11.18, Windows 3.11.9 양쪽에서 ollama와 nvidia-smi 명령을 찾지 못했다. 모델·GPU 속도는 미측정이다.
- S20. 소스 613f82decb694f86cb133613af4005469ee69fe3, 크기 148,902바이트, SHA-256 `f6acaa7d39c8ca501fe7c17f2b7e0bab32e87f2713541baaa9ace127aa5119fe`.
- [보관본 96ac8d0 재시험](https://github.com/hibi89/AXI/actions/runs/51762993128) Windows 59/59, Linux 56건 통과·3건 생략. 저장된 ZIP의 전체 SHA-256과 내부 파일별 해시, 새 폴더에서 실행한 285개 검사 및 로그 120행 확인. G1–G7 전체 통과와 실기기 인수는 미완료다.

# 자료 버전·검수·실험 · 2026-12-25 18:19 KST

[연구용 ZIP](packaging/AXI-a3e344e.zip) · [재현 예제](docs/ASSET_DEMO.md) · [교차 실험과 원시 행](reports/51761372969/summary.md)

- [d3ea907](https://github.com/hibi89/AXI/actions/runs/51761227194) 자료 버전 고정, 비선택 분기 자료 미조회, 선택한 자료 누락 시 보류, 결과 저장 전 권한 재검사. 보정 자료만 적용하며 일반 자원과 대형 파일 지연 읽기는 남았다.
- [cf377ff](https://github.com/hibi89/AXI/actions/runs/51761372969) 두 자료와 두 절차를 동일 과제에 적용했다. Windows와 Linux 총 24회 모두 일치했다. 분리 5단계에서 통합 3단계로 변경했을 때 각 조합 3회 중앙값은 이 표본에서 12.4~27.9% 감소했다. 다른 과제와 실기기로 일반화할 수 없다. 기존 절차를 기본으로 보존하고 사용자가 compact.v2를 선택해 검증 후 승격한다.
- [5d6d117 검수 결함](https://github.com/hibi89/AXI/actions/runs/51761551831) 순환 그래프를 package_invalid로 분류해 각 OS 1건 실패. 메시지 문자열에 의존하던 분류를 검증 단계별 처리로 변경했다. [a3e344e 재시험](https://github.com/hibi89/AXI/actions/runs/51761674245) 그래프 오류·포맷 손상·미검증·만료·철회·버전 충돌·단절 참조·정상 판정 7개 시나리오에서 예상 이슈와 관측 이슈 일치. 검수기의 읽기 전용 동작 확인. 독립 감사는 NOT_RUN.
- 보관 소스 a3e344e147138afbf9328bae930d31fa900a1bad, 크기 100,773바이트, SHA-256 `70bdb2763048da9f52ff36e12ba2d3c7cba1611ac83ee12d98bb8f61c9227cdf`.
- [9d4e8ad ZIP 재검증](https://github.com/hibi89/AXI/actions/runs/51761820225) Windows 50건 통과, Linux 47건 통과·3건 생략. 각 환경에서 보관 ZIP을 빈 폴더에 풀고 격리 모드로 자료 등록→명세 고정→정산→경험 추출·검증·승격→노드 내보내기→새 요청에 실행→합계 160과 3단계 확인→저장소 검수까지 재현했다.

## 2026-12-25 18:12 KST · 단일 시험군 수정

[최신 Windows 연구용 ZIP](packaging/AXI-7831e67.zip) · [직접 실행과 설치](packaging/OFFLINE.md) · [정산 실험](reports/51759617537/summary.md)

소스 7831e67a2ac9a3aecbae64aea759332022c3048a · [수정 검증](https://github.com/hibi89/AXI/actions/runs/51760713640). 이전 빌드는 bench run에서 B2–B5 중 하나만 선택해도 전체 조합을 실행했다. 선택한 시험군만 1회씩 실행하도록 수정하고 각 결과 파일이 40행인지 확인했다. 6개 시험군 × 3회는 bench compare에 한정한다. 압축본 82,605바이트, SHA-256 `a70aa344c04b15077d45b88b8b8445ef7f306b03c1c667c8f239810176d15a65`.

보관 커밋 33dbc5b6c6aa65a8192376cb57d125ed22bc88a5 · [재검증](https://github.com/hibi89/AXI/actions/runs/51760825009). Windows 39/39, Linux 36건 통과와 3건 환경상 생략. 두 ZIP의 파일별 무결성 확인. Windows에서 d8f60e0 설치 → 합성 과제 실행 → 7831e67 설치 → 이전 영수증 대조 → 새 데모 → 직전 빌드 복귀 → 동일 영수증 대조와 데모 성공. 두 버전은 동일 스키마다. 다른 스키마로의 이전은 별도 검증이 필요하다.

# AXI 연구 빌드 · 2026-12-25 18:09 KST

[오프라인 ZIP](packaging/AXI-d8f60e0.zip) · [사용법](packaging/OFFLINE.md) · [정산 경로 비교](reports/51759617537/summary.md)

현재 단계는 합성 과제 통합 및 Windows 연구 빌드다. 실제 모델 성적, 독립 미지 시험, 제품 인수와 출시는 보류한다. 아래 이전 인계 기록의 0/20은 착수 당시 기록이다. 각 단계 수용조건의 충족 여부는 다음 표를 기준으로 본다.

| 단계 | 실행 근거 | 남은 범위 |
|---|---|---|
| S01–04 | 설치·진단·TaskSpec·SQLite·작업 폴더 및 권한 처리 | 설정 프로필, Windows 파일 경합 안전성, 일반 자료 버전 잠금 |
| S05–08 | 로컬 어댑터·모의 응답·정산 계획 검증·정답 비교·40개 공개 변형 | 실제 모델, 일반 코드 작업 격리, 40개 독립 과제와 비공개 평가 |
| S09–11 | 절차 추출·반례·수동 승격·동명 검색·재사용·철회 | 일반 경험 검색, 데이터 출처·유효기간·호환성 |
| S12–16 | AXI 프로필 왕복·조건 분기·합류·복구·실패 시 이전 버전 선택 | 원본 호환, 일반 자원 지연 로드, 자료 변경 영향 추적, 자동 부분 재계획 및 복합 작업 |
| S17 | [b9a93ea 비교](reports/51759617537/summary.md) 경로별 120건, 2개 운영체제 | 실제 B0–B5, 최초 발견 비용과 손익분기점, CPU·RAM·GPU |
| S18 | [7f32b5b](https://github.com/hibi89/AXI/actions/runs/51759811268) HTML 표·자료 충돌·Python 규칙 2개·순서 검증과 중복 제거 | 전체 과제군, 자료×절차 교차 실험, 저장소 검수기와 독립 평가 |
| S19 | [d5efaec](https://github.com/hibi89/AXI/actions/runs/51759959594) Windows Tk 작업대 버튼으로 명세→대기 보류/복귀→실행→결과 확인 | 진행 중 작업 제어와 경험 관리 UI, 시각·접근성 검수 |
| S20 | [d8f60e0](https://github.com/hibi89/AXI/actions/runs/51760391655) Python 3.11 ZIP, 직접 실행·설치·데모·버전 포인터 복구·활성 앱 제거 | 실제 구버전 DB 이전, 장시간 복구와 목표 Windows 11 실기기 |

설치 실패 이력: [06901a4](https://github.com/hibi89/AXI/actions/runs/51760134066)에서 Windows Verify 실패. [진단 로그](https://github.com/hibi89/AXI/actions/runs/51760264323)에서 Get-FileHash 미탐지 확인. d8f60e0d803ea9b3107a27ed5e2576246fb233c7의 .NET SHA256으로 교체 후 Windows 35/35, Linux 33 통과·2건 환경상 생략. 두 러너 모두 82,185바이트, SHA-256 `025d96a68e0a2263f2709bcef3c113289b122595fe8aaf3c831930c9bef4f6bf`.

G1 빌드·단위 회귀 부분 확인, G2 오류 주입 일부, G3 자체 규격만, G4 합성 경로만, G5 NOT_RUN, G6 Windows UI 일부, G7 NOT_RUN. 독립 감사·인수 판정 없음. 다음은 미충족 기능과 증거 보강이다.

보관본 490b9e8242be2c23c6c3910051b45bcf4e04ea4d · [실제 저장 파일 재검증](https://github.com/hibi89/AXI/actions/runs/51760508833) Windows 36건 통과, Linux 34건 통과·2건 생략. 압축본 해시, ZIP CRC와 내부 파일별 해시 검사 포함.

# 개발 기록 · 2026-12-25 18:00 KST

소스 8c98e0462d74e1d1d3c2a906e495eb8952f4294f · [CI 51759352503](https://github.com/hibi89/AXI/actions/runs/51759352503) Linux·Windows Python 3.11 각 25건 통과. 출력 작성 후 영수증 확정 전 EVALUATING 상태에서 재개 불가한 문제가 코드 검토에서 발견됐다. 프로세스 종료 시 풀리는 실행별 잠금, 기존 내용 대조와 무덮어쓰기 복구를 적용했다. test_process_exit_after_write는 자식 프로세스를 쓰기 직후 종료하고 중복 진입 차단, 체크포인트 전부 복원, 출력 수정 시간 유지와 COMPLETED를 검사한다. 외부 부작용이 없는 정산 그래프만 지원한다.

- [S12–S15 포맷 검사](https://github.com/hibi89/AXI/actions/runs/51759085571) 987d793d99a04d1469d999d5bacc912d246a7222 · 각 21건. 잘림, 비트 변경, 인덱스 재해시 후 중첩·중복, 승인 철회와 메타데이터 변경 거부. 원본 규격 fa30a28aa61c166b519ddb2663c3620537767f4e 참고. 원본 바이너리와 런타임 미확보, AXI 프로필 자체 왕복만 확인.
- [S13–S16 분기와 복구](https://github.com/hibi89/AXI/actions/runs/51759229546) 4d23ef9b6467bfe96f0e60b894665630a2cda4fb · 각 24건. 두 키 정책의 분기·합류, 40입력 직접 계산과 그래프 비교, 순환·타입 오류, COUNT 전 인터럽트 후 3단계 복원과 2단계 실행.
- S01–S16 부분 구현. S08 독립 과제, 데이터 버전 별도 잠금, 일반화된 외부 모듈·자원 지연 읽기, 독립 평가와 S17–S20 남음. 실기기·실제 모델·G7 NOT_RUN. 주간 한도와 무관하게 아래 근거를 보존한다.

# 개발 기록 · 2026-12-25 17:57 KST

소스 36274182114bcf0ec307d791637d32fe85dbbd8a · [CI 51758854355](https://github.com/hibi89/AXI/actions/runs/51758854355). Python 3.11 Linux·Windows 각 17건 통과. S09–S11 정산 절차 추출, 동명 검색, 검증·수동 승격, 변경 입력 재계산, 정책 불일치 거부, 철회·복귀 및 승격 중 예외 주입 검증. 강제 프로세스 종료와 다중 자료 버전 잠금 미확인. 검증은 합성 범위에만 적용한다.

S05–S07 소스 b769afedbdd12c0ce5649d826e8af50b1486bce2 · [CI 51758538517](https://github.com/hibi89/AXI/actions/runs/51758538517) 각 13건 통과. 모의 Ollama 응답과 시간 초과·메모리 부족·호출 한도·규칙 충돌·독립 합계 함수 확인. 실제 모델·격리 코드 생성·비공개 채점·분야별 점수 미검증.

S08 소스 ca6007bd386376eed5334b0b9737919ce553bc41 · [CI 51758692310](https://github.com/hibi89/AXI/actions/runs/51758692310) 각 14건 및 정산 공개 회귀 40/40. [두 환경 결과](reports/51758692310/summary.md). 단일 과제군의 경로 검증이다. 40개 독립 백엔드 과제와 비공개 미지 시험, B0–B5 모델 실측은 남아 있다.

다음 AXNODE 포맷·안전 실행 및 S08 확장. S01–S11 부분 구현, P2 전체 미통과. 기존 기준과 기록은 아래 유지한다.

# 개발 기록 · 2026-12-25 17:52 KST

소스 2896edfa6cda14d66eb065b4803c295bcf5457fd · [CI 51758273874](https://github.com/hibi89/AXI/actions/runs/51758273874) · 기준 정책 3abfd068928a6f3ea8daf827230ebc7f6c967301

S01–S04 구현 후보, 수용 검증 진행 중. 표준 Linux Python 3.11.18과 Windows Server Python 3.11.9 각각 7개 시험 통과. 설치 후 doctor, 새 프로세스에서 접수·실행·재조회, 이중 실행 거부, 잘못된 계약, 실행 권한·경로 거부, 링크와 Windows junction, 원본 보존, DB 동시 읽기·트랜잭션 취소·영수증 수정 방지 확인. 실패 주입은 예외 수준이며 강제 종료 복구와 Windows 경합 내성은 미확인. 작업 루트는 전용 신뢰 디렉터리로 한정한다.

계약 검사만 L1로 실행한다. 모델 호출 0건은 계약 검사의 결과다. v1.1 노드·자료 잠금과 통합은 후속 과제. 다음 S05–S08. G1–G7 전체 판정, 실제 모델·GPU·목표 PC·독립 감사 NOT_RUN. 이전 기록은 아래 보존한다.

# v1.1 인계 · 2026-12-25 KST

[Codex 전달문](CODEX_START.md) · [작업 브랜치 최신 상태](https://github.com/hibi89/AXI/blob/dev/axi-v1/STATUS.md)

설계 및 수용조건 갱신. 개발 기준 468bfe178e993db7dff9733d5e88f1a2af130744에는 환경 준비 스크립트가 추가됐다. 제품 구현 0/20, 실험 NOT_RUN. 다음 READY는 S01. 아래 v1.0 기록은 이력이며 브랜치가 이미 존재한다.

# AXI 개발 상태

2026-12-25 KST · dev/axi-v1 · 설계 기준 0a179a83edecdf18d14058280344409990afa85d

- 개발 브랜치 생성 및 클라우드 작업 인계. main 설계 원본 유지.
- 실제 AXI 구현 후보 0/20 SWU. P2 G1–G7 통과 증거 0/7. 공식 가중률 UNASSESSED.
- 최초 클라우드 환경에서 Python 3.12.16 및 SQLite 임시 DB 연결 확인. python3.11, ollama, nvidia-smi 명령과 NVIDIA 장치 미확인. 후속 환경에서 재탐지한다.
- 제품 테스트·실제 모델 실험·Astra 비교·Windows 패키징·1050 Ti 인수·독립 검수 모두 NOT_RUN.
- 다음 작업은 [HANDOFF](HANDOFF.md)와 [클라우드 절차](docs/CLOUD_RUNBOOK.md)에 따라 S01 → S02/S03 → S04 구현 후 S05–S20 계속 진행.
- 사용자 PC 사용, 유료 자원, 외부 민감 데이터 전송, main 병합, 배포는 이번 임무에서 제외.
