# AXI research protocol v1.0
## 1. 실험 설계
목적: 모델과 하드웨어를 고정하고 **과업 해결의 품질 향상, 연산 효율, 경험의 일반화**를 측정. AXI의 성능 claim은 데이터에서만 나온다. 90/95점은 연구 수용 목표이며 수학적 보장 아님.

### 시험군
| Arm | 조건 |
|---|---|
| B0 | 동일 모델, 동일 도구·작업 공간·요구 입력·시간/호출 한도, 일반 에이전트 |
| B1 | B0 + 검증/재시도만 |
| B2 | B1 + 경험 검색 및 관련 context |
| B3 | B2 + 결정 조건/작업 그래프 재사용 |
| B4 | B3 + AXNODE/검증된 deterministic module, budget routing |
| B5 | B4의 경험 압축/재조합/adaptive routing 전체 |
| C | 사용자가 허용한 고성능 클라우드 모델 참조 결과(모델/버전/도구/한도/시점 명시, 가용하지 않으면 NOT_RUN) |
Fixed-budget(예산 동일)과 fixed-quality(동일 수용점까지 필요한 비용)를 분리. 반복 경험형 평가와 처음 보는 problem family 일반화 평가도 분리. 모델 weight/temperature/context/seed(지원 시), 도구·버전, dataset hash, 환경, 실행 순서, 시간 상한을 manifest에 기록. 모델 없이 fixture response를 쓴 결과는 deterministic/path verification으로 별도 기록.

### 데이터
초기 backend 40개(훈련/개발 20, validation 10, held-out 10) 작은 독립 합성/허가된 프로그램 과제와 명시 오라클. 5개 도메인 확장 시 동일 최소 표본으로 시작, 각 과제 family 단위로 split(파라미터만 바꾼 변형이 train/test에 섞이지 않게). 독립 unseen suite는 실험 전 고정. 통계적 확정에는 표본 확대 필요. 공개한 held-out은 향후 새 holdout으로 교체하고 이전 평가 기록 보존. 같은 정답 문자열 재생성·test memorization 금지. 테스트 oracle/labels 및 golden artifacts는 solver read 경로에서 분리. 각 설정별 최소 3회 반복 후보, 비용/시간 제약 시 실제 반복 수 명시. 평가 시 seed/order 기록, scorer version pin. 오류 및 timeouts 포함하여 전체 분모를 유지. 개발 도중 점수 기준 바꾸면 버전 새로 만들고 이전 결과 비교 분리.
## 2. 분야별 100점 루브릭(초기 제안)
| 영역 | 분류와 점수 | hard gate |
|---|---|---|
| BE | 요구 충족 30, 정상/실패 기능 25, 데이터/API 계약 15, 보안 15, 회귀 10, 유지성 5 | 필수 요구 실패, unauthorized write, corruption, build/test 불가 |
| FE | 요구·화면 기능 25, 렌더/반응형 15, 상호작용 20, 접근성 10, 시각 디자인·레퍼런스 적합 20, 성능/회귀 10 | 주요 사용자 플로우/critical accessibility 실패, uncaught error |
| Research | 정확성 30, 출처 검증 25, 질문 충족 20, 상충 자료 처리 10, 재현성 10, 가독성 5 | 출처 조작, 근거와 결론 불일치, 핵심 사실 미검증 |
| Code QA | 결함 탐지 30, 근거·재현 25, 거짓양성 억제 20, 심각도 분류 15, 범위/누락 10 | 치명 결함 누락, 근거 위조 |
| Workflow | 결과 정합성 35, 조건/예외 20, 복구/멱등 20, 실행 안전 15, 유지성 10 | 중복 외부 효과, 데이터 손실, 권한 위반 |
세부 체크 ID·weight·oracle·critical flag를 JSON 매니페스트로 명시. pass/fail 또는 사전 정의된 partial criterion; 확인할 수 없는 항목 UNASSESSED로 표시하고 통과 취급 금지. subjective 항목은 독립 평가자 블라인드 A/B와 평가 기준, disagreement 기록. FE screenshot과 기능 evidence를 함께 수집. 연구는 자료가 최신이어야 하면 허가된 외부 조사 별도 실행하며 offline cloud answers와 구분.
## 3. 측정 지표
- quality: 점수 분포, median, worst/p10, pass@budget, critical failure %, domain coverage, unknown count.
- 효율: 실제 모델 호출 횟수, prompt/eval tokens(서버 실제 usage, 없으면 UNMEASURED), 모델 생성 latency/total wall-clock, CPU/RAM peak, GPU VRAM peak (프로세스와 전체 사용량 구분 가능할 때), disk/network bytes, cache hit, 실행 섹터 수, total errors/retries.
- 학습: 경험 승격률, 적용 성공/false reuse, stale detection, 품질 추세, 모델 0 호출 성공 비율, 평균 lookup + validation 비용, 실패 fallback.
- 정확한 수식: 절감률=(B0 사용량-AXI 사용량)/B0 사용량. 분모 0은 N/A. 누적 비용 비교는 cold discovery + candidate extraction + validation/promotion + storage + periodic revalidation + warm execution 비용 포함. break-even N = 초기 추가비용 / 1회 warm 절감비용(양수일 때만), 품질이 동등한 경우. 1회 고품질 사례를 전체 성능 통계로 일반화 금지.
- 품질 기준: 최초 목표 검증에서 held-out median ≥95, 최소 90점 과제 비율 ≥90%, critical failure 0건, B0 대비 score noninferiority(사전 허용 차이 2점) 및 paired 비교. 토큰/시간 중 최소 하나에서 실측 median 20% 개선 제안, 다른 지표의 악화 및 시간/비용 overhead도 보고. 표본 작으면 탐색적 증거로 표시. 숫자 기준은 프로토콜 v1의 연구 목표, 사용자 승인 공식 출시 가중치 아님.
- 클라우드 참조 C와의 비교는 blind 동일 artifact 평가, 결과 품질과 비용/대기 시간 분리. 접근/권한이 없으면 미실행. "Astra급" 주장은 실제 특정 suite/버전 결과에 한정할 것.
## 4. 첫 실험
합성 Python 작은 CRUD/CSV backend task family: 정산 오류 재현, 변경 API schema 적용, boundary/exception 조건·중복 방지. train에서 baseline 생성 및 검증, 경험을 extraction+AXNODE 안전 opcode로 저장. held-out에서는 경로/스키마/금액/오류 처리 조합 변경, 동일한 expected semantics에서 reroute/partial replan 검증. 포함할 역례: 이전 경험의 조건과 새 요구 충돌, 변경된 모듈 hash, 이전 테스트와 상이한 요구, 모델 timeout·GPU OOM; 적절한 HOLD/재탐색이 정답인 경우도 오라클 포함.
## 5. 클라우드 우선 실험
환경별 표기: CLOUD_CPU_SYNTHETIC, CLOUD_GPU_MODEL, CLOUD_WINDOWS_TEST, TARGET_WINDOWS_1050TI. 클라우드에서 합성·회귀/ablation 수행. 모델 runtime 없으면 fixture 검증과 CPU bench만, 유료 GPU 사용 승인 전 HOLD. Windows runner로 OS 단위검사 가능 시 활용, 실제 GTX1050Ti 테스트 대체 금지. 정확 target 프로파일: GPU driver, GPU dedicated VRAM+시스템 RAM available/peak, CPU, disk, runtime/model SHA/version, context, offload, app baseline idle, wall time. 초기 목표 4GB VRAM 범위와 16GB RAM 시스템 내 안정 동작, OS 여유 확보는 실제 측정 후 설정. 해당 환경에서 최소 golden E2E, 8시간 장시간 실행(안전 cap·중단·복구), warm/cold 비교, 동일 suite subset으로 실제 수치 기록. 자원 과부하 시 GPU 감소/CPU fallback/정지 정책 검증. 기기 연결 없이 실기기 결과를 만들지 않는다.
## 6. 보고서 형식
run_id, arm, commit, dataset/split_hash, task_id, score/hard_gates, quality artifacts, actual model usage, wall-time, CPU/GPU/RAM, costs, exit status, failure reason, provenance, operator/evaluator, started/ended UTC+KST; 비교 표와 실패 목록, fixed budget 조건, CI run URLs. 실제 수행하지 않은 arm·항목은 NOT_RUN. 연구결과가 가설을 반증하면 원인과 차기 실험을 기록.
