# AXI (A×I) Final Research Blueprint v1.2
2026-12-30 KST · hibi89/IL-LABS-VonNeumann · 개인 독립 연구 · P0 설계 기준선

**2026-12-30 개정** · [최종 장면에서 역추적하는 개발 방식과 시간 추정](ULTIMATE_BLUEPRINT.md)을 적용한다. 처음부터 사용자 결과와 복구 화면을 만들고, 각 기능의 최소 구현을 연결한다. 한 기능의 실패를 다른 기능의 입력·검증 조건에 반영한다. 체크 항목 비율은 성과 지표로 쓰지 않는다.

**2026-12-25 개정** · 제1원칙은 사고의 경량화다. §12에 플랫폼·노드·자료·검수의 분리와 지속 개선을 정의한다. [Codex 전달문](../CODEX_START.md)과 개발 큐의 추가 수용조건을 함께 적용한다.

## 1. 문제와 목표
**Artificial × Intelligence. Multiply Intelligence, Minimize Computation.** 인공적 도구, 구조, 검증, 경험의 곱셈적 결합으로 작은 모델의 실제 문제 해결 효율을 높인다. 클라우드 GPU가 많다는 이유만으로 비효율을 단정할 수 없으며, AXI의 경쟁력은 동일 과업의 결과·비용·자원 실측으로 판정한다.

사용자 목표는 개인 PC에서 무료로 웹 GPT와 Codex의 핵심 역할(리서치, 기획, 코딩, 테스트, 오류 수정, 검수)을 수행하는 에이전트다. GTX 1050 Ti 4GB/16GB에서 GPT-6.3 Astra급 이상 결과는 **연구 목표**다. 범용 동급 성능을 약속하지 않는다. 하드웨어 제약에 맞추어 로컬 모델을 효율적으로 운영하고, 최초 문제 해결에서 검증된 판단·작업 순서·작은 실행 기능을 축적하며 유사 문제에 재사용한다. 새로운 문제와 적용 범위 밖에서는 탐색 및 검증으로 돌아간다.

### 성공의 세 층
1. 기능적 성공: CLI/데스크톱 작업대에서 실제 프로젝트에 읽기→설계→격리 구현→검수→승인→반영이 동작한다.
2. 연구 성공: 같은 로컬 모델의 기본 에이전트 대비 미지 문제 품질을 유지/개선하면서 모델 호출, 입력/출력 토큰, 총 경과시간 및 소요 자원을 줄인다. 실패 여부도 공개한다.
3. 최종 목표: 분야별 기준점 90/95점과 독립적인 고성능 클라우드 모델 비교를 통과하고 하드웨어에서 재현한다. 분야별 성적과 범용 지능을 구분한다.

### 고정 조건
- 최종 운영: Windows 11 Pro, GTX 1050 Ti 4GB, RAM 16GB, Python 3.11, PowerShell 5.1, Ollama/Qwen3-4B-Instruct 사용자 보유 모델 우선. 모델 실제 ID·양자화·컨텍스트는 측정 기록에서 확인. WSL2/VM/Docker 필수화 금지.
- 무료·로컬 우선, 유료 API 및 클라우드 PC 비용 지출 금지(별도 승인 시만). 오프라인 실행 가능한 핵심.
- 개발과 대부분의 합성 테스트는 클라우드 실행 환경에서 진행하고 최종 목표 기기 검증은 마지막 별도 단계. 클라우드의 더 높은 성능을 목표 기기 성적으로 보고하지 않는다.
- 목표 범위 전체를 처음부터 설계하되 기능을 작은 수직 단위로 구현한다. 코드·설계 출처를 보존하고 타 프로젝트에 무단 쓰지 않는다.

## 2. 기존 자산 및 책임 경계
2026-12-25 관측한 remote ref와 SHA. 해당 문서/구현의 권리 및 호환성 확인 후 선택적으로 연결한다.
| 자산 | 관측 ref / SHA | AXI에서의 역할 |
|---|---|---|
| [MLA](https://github.com/hibi89/my_local_ai/tree/dev/instant-implementation-v1) | dev/instant-implementation-v1 / 9f804c5d43eda116980ca5453499237e0ca0a787 | 작업 큐, 로컬 모델 연결, 제한된 코딩 실행의 참고 및 어댑터 후보 |
| [EAI](https://github.com/hibi89/EAI/tree/feature/eai-v32-owner-rebuild-20261119) | feature/eai-v32-owner-rebuild-20261119 / 872e2aa1d2eb759b6fdec9c046f22453ddaee738 | Architect/Player/경험 학습·CPU 분석 참고, 조언자로 제한 |
| [AX ZERO](https://github.com/hibi89/Freelancer/tree/product/ax-zero-local) | product/ax-zero-local / 3f55a831cb7f8ab85cd49bc3cee8470d0310d5ac | 검증 경험의 실행 프로그램화, 현재 설계 기준으로 연결 후보 |
| [AXNODE](https://github.com/hibi89/Freelancer/tree/product/axnode-sector-runtime) | product/axnode-sector-runtime / fa30a28aa61c166b519ddb2663c3620537767f4e | 독자 확장자 A안, 섹터/DAG/지연 호출 규격의 원본 |
| [IL LABS Quality Engine](https://github.com/hibi89/IL-LABS-Quality-Engine) | 별도 검증 후보, 현재 저장소 존재만 확인 | 요구사항·논리 검증 연계는 별도 계약·실증 필요 |

**AXI**는 연구 실험을 통제하고 품질·연산의 최적화를 연구하는 독립 경험 기반 에이전트다. 기존 제품을 병합하거나 대체하지 않는다. 기존 코드 사용 전 라이선스 및 실제 구현/테스트 확인, git pin과 adapter 경계 작성. 기존 AXNODE v0.1의 19 PASS는 별도 POC 기록이며 AXI 호환성 성적으로 전용할 수 없다.

## 3. 전체 시스템
```mermaid
flowchart TD
  U["사용자 요청·제약"] --> T["TaskSpec 정규화"]
  T --> R["기존 경험 검색·적합성 검사"]
  R --> G{"적용 범위 일치?"}
  G -->|예| N["AXNODE 계획·모듈 실행"]
  G -->|아니오| M["로컬 모델 + 도구 탐색"]
  M --> X["격리 작업·후보 생성"]
  N --> X
  X --> V["독립 증거 검사·분야 채점"]
  V --> J{"수용조건 통과?"}
  J -->|실패| H["원인 분류·국소 재탐색"]
  H --> M
  J -->|통과| O["결과 및 실행 영수증"]
  O --> L["경험 추출·일반화·압축"]
  L --> C["별도 데이터 검증·승격"]
  C --> R
```

| 모듈 | 책임과 경계 | 기본 구현 |
|---|---|---|
| Task Intake | 사용자 의도, 요구 ID, 입력·산출물, 제약, 승인 범위를 계약화 | dataclasses + JSON Schema, 미정 사항 질문 또는 명시적 가정 |
| Router / Budget | 비용·위험·예상 적합성 기준 경로 결정. 모델 없이 가능한 처리를 우선 | 규칙 및 실측 보정, 모델은 필요 시 1개 |
| Experience Store | 조회·버전·적용 조건·성적·실패 이력 | SQLite, FTS5 가능 시, 없어도 토큰 검색. 로컬 content-addressed 파일 |
| Solver | 최초 계획·후보 작성, 도구 기반 검색·오류 수정 | Ollama localhost adapter, test double 별도 표기 |
| Tool Broker | Git/파일·검색·AST·테스트·모델/명령 연결, 실행 정책 | 타입 계약, subprocess allowlist, 분리 workspace |
| Evaluator | 요구·실행·안전·재현성 평가 및 오류 분류 | assert/oracle, 테스트, 독립 검수 연결 |
| Experience Compiler | 결과/실패에서 재사용 후보 추출, 파라미터화·정리·검증 | 제한 IR, DAG, 독립 모듈화, AXNODE exporter |
| AXNODE Runtime | 필요한 섹터만 읽고 호출·checkpoint·결과 합류 | 기존 명세 호환 adapter + 안전한 typed VM |
| Ledger/Scheduler | run·budget·trace·측정·취소·복구 | SQLite 상태 머신, 기본 직렬 실행 |
| Research Console | 사용자 작업·실험·경험·증거·성능 보기 | CLI 선행, localhost/Windows UI 후행 |

## 4. 추론/의사결정 경량화
목적은 문제 해결 성능을 구성 요소별로 분해하고 각 병목의 개선 효과를 검증하는 것이다.

### 4.1 TaskSpec (필수 계약)
task_id, family, objective, requirements[{id, text, weight, critical, acceptance_ref}], input_refs[{path,sha256,sensitivity}], constraints{offline,budget,allowed_paths}, output_schema, environment_fingerprint, risk_class, evaluator_version, approved_capabilities. 모델의 자유 텍스트는 계약 후보로 파싱하고 스키마 검증에 실패하면 실행 금지. 필수 요구의 불명확성은 UNKNOWN으로 두고 사용자 확인 필요 시 HOLD.

### 4.2 라우팅과 탐색
- R0 결정적 도구: 정해진 수식, AST/정적 분석, 파일 조작, 검증된 workflow를 규칙 기반 호출한다.
- R1 근접 경험: family/언어·프레임워크 버전/입력 구조 등 hard filter, 조건·효과·유사성·성적·최근 실패를 이용해 top-k를 검색한다. 후보가 적합해도 실행 후 검사.
- R2 경험 조합: 2개 이상 검증된 모듈의 typed port·부작용·순서를 확인하고 DAG를 작성. 각 부분의 성능이 전체 성능을 보장하지 않으므로 합류 검사 필수.
- R3 모델 보조: 경험이 맞지 않거나 작은 결정이 필요하면 관련 정보만 모델에 전달하고, 계획·출력은 구조화한다.
- R4 재탐색/사용자 도움: 실패 지점 역추적→원인 분류(입력 변화, 조건 누락, 구현 오류, 자원 부족, 평가 불명확)→해당 섹터/판단만 재시도. 예산 초과·위험 상태는 정지 및 근거 보고.

비용-품질 의사 결정의 초기 식은 feasible(route) AND maximize(v̂ - λt·t̂ - λm·m̂ - λr·risk̂)로 제안한다. 모든 예측·가중치는 실험용이며 조정 전에 고정한다. hard constraints는 점수로 상쇄되지 않는다. 초기 모델 토큰 예산 및 시간·메모리 상한은 프로파일 결과와 사용자 설정으로 결정. 추정치가 없는 경로는 저위험 baseline부터 측정한다. 하나의 성공 해법만 남겨놓는 과적합을 피하고, 필요 시 서로 다른 해결 전략을 보존한다.

### 4.3 피드백과 경험 컴파일
1. 작업마다 사용 모델/버전, 도구·입출력 다이제스트, 공개 가능한 구조화 판단 조건, 실행 단계, 결과와 평가를 기록. 모델의 숨은 사고를 수집하거나 재현할 필요 없음.
2. 독립적으로 검증 가능한 결정 변수·전제조건·반례·작업 순서·상호의존·입출력 효과를 추출하여 CandidateExperience로 저장.
3. 상수·프로젝트 종속 경로·불필요한 시도 제거, 입력 템플릿/단위 기능 추출, 동일 기능 결합, graph pruning/공통 하위 표현 제거 후보 생성.
4. 원래 workflow와 축약 후보의 출력·부작용·실패 경로를 differential test한다. 동일하지 않으면 유지/범위 축소/폐기.
5. 새로운 held-out 변형·실패·권한·회귀 테스트로 평가 후 승인된 버전만 promoted. 반드시 baseline 비교와 출처·이전 버전 보존.
6. 누락 회복 및 변화 감지: 스키마/버전·환경 변화, 정확도 하락, 권한 변경에 따라 해당 module/experience만 stale→quarantined. dependent graph에서 영향받는 경험을 재검증한다.
7. 단순 프로그램으로 대체 가능한 절차는 AX ZERO 방식의 실행 IR로 컴파일하여 AXNODE에 포장한다. 모델 호출 0이 되는지 실측한다.

### 4.4 자원 효율
- 동일 모델과 동일 작업에서 prompt·context 축소(관련 파일/AST 결과 검색), compact typed state, 검색 인덱스, KV cache 또는 모델 서버가 실제 제공하는 캐시 기능을 검증한 뒤 사용.
- CPU로 할 수 있는 파싱·정적 분석·수식·테스트는 CPU/도구로 보내고 GPU는 모델 추론에 사용. 다중 GPU 필수 금지.
- 기본 단일 모델 동시 요청 1, 작업 동시 실행 1, 필요 시 sector 종료→리소스 해제 후 다음 실행. 더 큰 모델의 CPU offload는 실제 효율이 좋을 경우에만 선택, 4GB VRAM 적합 여부는 평가 전 미확인.
- 모델 양자화·증류·adapter 미세조정은 별도 실험 트랙. 초기에는 모델 가중치 변경 없이 방법론 효율을 먼저 검증하며 모델 학습·데이터 수집·라이선스·비용은 별도 승인/검증.
- 상태 resume, 일정·일시정지, 중단 시 rollback, 체크포인트로 저사양의 느린 실행을 허용. 단순히 시간을 늘려 95점으로 판정하는 편향 방지.

## 5. AXNODE — 경험과 실행 능력의 파일 단위
기존 AXNODE 원형은 하나의 바이너리 파일 안에 제어/기능/참조 섹터, 실행 순서를 기록하고 호환 런타임이 지연 해석한다. AXI는 이를 **판단과 절차 및 검증된 실행 기능을 재사용하는 저장 형식**으로 확장한다. 원본 AXNODE 포맷은 변경하지 않는다. AXI는 기존 버전에 맞는 안전 서브셋으로 export하고, 호환되지 않는 신규 경험 메타데이터는 sidecar 또는 기존 타입의 안전 payload로 병행한다. [상세 계약](AXNODE_CONTRACT.md).

예: coding-documentation.axnode → 요구 추출 → 변경 대상 함수 결정 → docstring 정규화 → 테스트/린터 → 결과 검수. 내장 규칙은 inline, 로컬에 설치된 검증 도구의 참조는 external. 필요 시 업무 단계가 서로 다른 시점에 실행될 수 있으며 checkpoint/resume과 join으로 완료한다. 원격 실행·다운로드는 기본 비활성. GitHub에 올려진 파일 자체가 연산을 하지 않으며 참조된 프로그램/모델은 실제 실행 위치에 있어야 한다.

## 6. 데이터 및 인터페이스 설계
### 저장 구조
- src/axi/{task,router,model,tools,experiences,compiler,axnode,eval,scheduler,ledger,cli,ui}/.
- .axi/workspaces/<run-id>/ (복사된 실험 작업 트리, 실제 사용자 원본과 분리)
- .axi/store.sqlite: tasks, runs, steps, receipts, artifacts, experiences, experience_versions, module_refs, eval_cases, eval_results, measurements, approvals, revocations. SQLite WAL, 트랜잭션, schema migration version, backup/restore 검사.
- .axi/objects/<sha256>: 실행 전후 스냅샷, artefact, input/output 증거. 비밀·원본 고객 자료 저장/전송 금지. 로그 내용은 redaction 및 최소 수집.
- .axi/experiences/*.axnode + manifest/registry: immutable content hash, scope, trust state, dependencies, expiration/review.
- benchmark split manifest 및 합성 fixture는 Git; 실험 로컬 결과는 최소 민감정보의 JSONL/CSV.

### 경험 버전 계약
id/version/digest, family, input_schema, output_schema, applies_if/excludes_if, feature_signature, DAG_ref, module_refs, effects, allowed_capabilities, model/tool_version, provenance_refs, evidence_refs, score_by_rubric, cost_profile, success/failure counters, status{draft,validated,promoted,stale,quarantined,retired}, parent_version. 상태 변경 audit event. 검색 시 promoted만 실제 자동 실행; draft/validated는 격리 평가만.

### 실행 계약
run_id, request_id/idempotency_key, task_digest, plan_digest, step_id, input_digests, output_digests, state, retries/timeout, budget_snapshot, evaluator_result/receipt, parent_receipts. QUEUED→PRECHECK→RUNNING→EVALUATING→COMPLETED/FAILED/HOLD/CANCELLED. 복구 시 재실행 가능한 step만 도구 부작용 확인 후 수행. 명령 실행은 argv 배열·cwd·env allowlist·timeout 기반; shell 문자열 eval 금지.

### API / CLI (목표)
axi doctor; axi task submit --spec task.json; axi run <id> --workspace <dir>; axi run pause/resume/cancel <id>; axi experience search/promote/inspect/rollback; axi node pack/inspect/validate/run; axi bench run --suite backend --arm base; axi report --run <id>; axi export --redacted. 모델 adapter generate(request,budget) → structured response/usage; tool adapter dry_run/execute/cancel → receipt; evaluator evaluate(artifact, spec, private_oracle) → result; node adapter resolve/execute/checkpoint → receipt. 명령 미구현 상태에서 문서 예시는 실제 작동처럼 표시 금지.

## 7. 품질 평가와 연구 설계
[실험 규약](EXPERIMENT_PROTOCOL.md). 백엔드, 프론트엔드, 리서치, 코드 검수, 반복 업무를 각기 다른 기준으로 계량화한다. 공통 수용점 90점, 목표 95점 후보. 권한·데이터 손상·위조·필수 기능·실행 유효성 hard gate가 하나라도 실패하면 점수에 관계없이 FAIL. 인간 평가가 필요한 UI/리서치 분야는 기계 점수와 분리하고 판정 근거를 남긴다.

기본 모델 에이전트 vs 동일 모델+AXI vs 선택적인 고성능 모델 참조 결과. 설계/완성 목표의 분리, baseline 동등 예산, holdout 누수 금지, 실패 포함, 순서·하드웨어·모델 버전 고정. 반복 사용에 따른 품질과 비용 변화를 학습곡선으로 기록. 품질/비용 개선의 원인을 개별 구성 요소 ablation으로 평가한다.

## 8. 화면 및 사용자 경험
하나의 연구 작업대(초기 CLI, 후속 로컬 Windows UI). 홈: 작업 큐/모델/실측 RAM·VRAM/디스크/실행 현황/중단 버튼. 작업: 사용자 목표와 요구사항 입력, 읽기/쓰기 범위 및 policy preview, 결과 diff, 테스트 영수증, 승인. 경험: 도메인·조건·적용 범위/반례, AXNODE graph+섹터 정보, 버전/승격/격리/rollback. 연구: 동일 문제 arm 비교, 실측 token·시간·RAM·VRAM·품질, 실패 사례, 미검증 표시. 파일은 더블클릭 즉시 실행하지 않고 inspect/permission preview 후 명시적 실행; OS 파일 연결은 후속 선택 기능.

## 9. 보안·운영·복구
기본은 합성 데이터·읽기 전용 원본·격리 작업 영역. 모델 및 파일 내용은 불신 입력이다. 위험 요청/프롬프트 인젝션/공급망 변조/reparse point·symlink 탈출/절대 경로·TOCTOU/oversized payload/SQL injection/명령 주입/권한 상승/비밀 유출/무한 실행 테스트. localhost API는 loopback 바인딩과 로컬 세션 인증/CSRF 보호. 네트워크 기본 deny(로컬 모델 loopback만 등록), 임의 실행 가능한 생성 코드는 안전한 격리가 검증되기 전 사용자의 OS에서 자동 실행하지 않는다. Python subprocess는 자체 보안 샌드박스가 아니다. 초기 신뢰 경계는 선언형 IR/허용 도구/합성 코드 테스트. Windows 실제 파일·명령 위험은 저권한 OS 경계와 사용자 승인 별도.

원본 변경은 diff 리뷰+별도 승인 후 제한적 반영, git branch/disposable checkout, 원본 SHA/백업/rollback 유지. 원격 호출/개인 자료 전송/유료 서비스/운영 배포/보안 설정 변경은 별도 GO. 해시 검증은 손상 감지이며 서명·권한과 동일하지 않다. Crash recovery, timeout, memory guard, disk quotas, audit ledger, artifact 검증을 구현·시험할 것.

## 10. 클라우드 개발과 최종 이관
- 기본 개발/실험 환경은 지금 사용 가능한 Codex 실행 환경 및 허가된 무료 GitHub Actions. Linux에서 Python 단위/합성 통합, 모델 없는 deterministic fixture, 파일 포맷/fuzz, 자원 오류 주입, Windows hosted runner가 가용하고 무료 한도 내라면 Windows 테스트. GitHub runner를 24시간 무료 영구 PC로 취급하지 않는다.
- 실제 모델이 필요한 대규모 실험은 이용 가능한 승인된 클라우드 PC/GPU에서 동일 모델·버전·장치 정보를 고정하고 별도 profile로 기록. 현재 무료 GPU 및 클라우드 모델 가용성 NOT_VERIFIED. 유료 결제 금지. CPU-only cloud 실험은 정상 기능 검증 및 별도 성능 결과로만 취급.
- 실기기 이관: Python 3.11/PowerShell 5.1 native setup, 오프라인 재현 가능한 패키지·잠금 의존성·sha256 manifest, 로컬 Ollama 준비 확인, existing model ID/VRAM/driver probe, 사용자 원본을 건드리지 않는 synthetic workspace. 1050 Ti 실제 성능, GPU offload, 메모리/thermal/장시간 체크포인트, sleep/resume·강제 종료 후 안전 복구를 인수시험에서 수행. WSL2/VM/Docker 금지.
- 원격 환경에서 실험할 때 목표 PC의 4GB/16GB 예산을 software cap으로 모사하는 것은 사전 선별/회귀용이다. 진짜 GPU 성능/드라이버 검증으로 간주하지 않는다.
- 배포: 개인 로컬 패키지, 외부 판매·제품 게시 범위 아님. 최종 사용자 GO 전 실제 작업 데이터·원본 저장소 반영 금지.

## 11. 완료 정의와 개발 인계
[구현·검증 큐](IMPLEMENTATION_PLAN.md)의 SWU 의존성은 실제 실행과 인수 근거에 적용한다. 개발은 최종 결과에 필요한 연결부터 시험한다. P1 구현 후보 완료, P2 필수 검사·실험·실기기, P3 독립 검수, P4 사용자 인수. 달성 여부는 측정 데이터로 판단하고 실패가 있으면 해당 가설과 분야 성적을 그대로 기록한다. 설계의 연구 가설이 반증되어도 결과를 숨기지 않는다. 최종 완료의 핵심은 현재 하드웨어에서 사용 가능한 독립 에이전트와 경험 기반 재사용 성능을 재현 가능하게 입증하는 것이다. 클라우드 동급의 보편 성능을 입증하지 못했다면 해당 주장 HOLD.

## 12. AX 플랫폼과 AXNODE의 장기 설계

**제1원칙은 사고의 경량화다.** 같은 수준의 품질과 안전을 유지하는 경로 중에서 새로 판단할 부분이 가장 적은 경로를 찾는다. 비용에는 검색, 조합, 검증, 실패 후 재시도, 학습 및 유지까지 포함한다. 모델 호출이 줄어도 전체 시간이 늘었다면 두 결과를 함께 보고한다.

### 사용자가 경험할 동작

“입고 내역을 검증하는 프로그램을 만들어줘”라고 입력하면 플랫폼이 작업 조건을 정리한다. 사용자가 직접 ‘백엔드’로 검색해도 같은 목록이 나온다. 화면에 백엔드.axnode의 적용 조건, 세부 절차, 연결 데이터 버전, 마지막 시험 범위, 실패 사례와 예상 비용을 보여준다. 선택하면 필요한 하위 기능만 불러오고, 새 요구와 충돌하는 판단만 로컬 AI에 질문한다. 사용자는 결과물·변경 내역·실제 선택 이유·검수 증거를 확인하고 이전 방식으로 재실행할 수 있다.

~~~mermaid
flowchart TD
  A["AX 플랫폼 · 요청과 권한"] --> B["검색 · 적용 조건 검사"]
  B --> C["AXNODE · 실행 계획"]
  B -->|판단이 필요한 부분| D["AXI · 로컬 모델"]
  D -->|계획 후보| C
  C --> E["런타임 · 필요한 단계만 실행"]
  F["버전이 고정된 외부 자료"] --> E
  E --> G["검수 노드 · 독립 시험"]
  G --> H["결과와 실행 기록"]
  H --> I["개선 후보 · 비교 실험"]
  I -->|승격된 버전만| B
~~~

### 12.1 책임과 교체 가능성

| 구성 | 책임 | 변경 원칙 |
|---|---|---|
| AX 플랫폼 | 요청, 검색, 권한, 작업 큐, 실행 취소, 증거 및 이력 표시 | AXI에서 로컬로 먼저 동작한다. 향후 SOVIA 연결은 어댑터로 처리한다. |
| AXI | 결정적 규칙, 계획 탐색, 경험 비교, 선택적 로컬 모델 호출 | 모델 교체 시 기존 노드를 유지하고 모델 의존 단계만 재평가한다. |
| AXNODE | 실행 가능한 제한 명령, 조건, 순서, 분기, 합류, 예외 처리와 검증 참조 | 원본 바이트 규격을 보존한다. 런타임이 지원하지 않는 기능은 실행하지 않는다. |
| 자료 저장소 | 예제, 규정, 템플릿, 도구, 시험 자료와 출처 | 본문은 별도 저장한다. 각 실행은 정확한 버전·다이제스트를 고정한다. |
| 검증 저장소 | 버전별 성적, 반례, 실패, 대조군, 변경 사유, 폐기·복귀 기록 | 실행 노드가 자기 점수나 신뢰 수준을 수정할 수 없다. |

유일한 실행 주체는 해당 실행의 정책을 적용하는 런타임이다. 모델은 제한된 후보를 반환한다. 승인 권한과 평가기 변경 권한은 주지 않는다. 파일을 복사해서 다른 PC로 옮기면 필요한 자원·기능·권한 목록부터 확인할 수 있어야 한다.

### 12.2 검색에서 실행까지

1. 사용자 표시명·별칭(백엔드, backend)과 영구 ID를 분리한다. 이름이 같아도 덮어쓰지 않는다. 정확 ID → 별칭 → 태그와 입력 스키마 순으로 검색한다. 검색 결과가 모호하면 조건을 좁히거나 선택을 요청한다.
2. 후보의 입력·출력 형식, 환경, 도구 버전, 제외 조건, 위험도, 권한, 검증 유효성을 먼저 검사한다. 부적격 후보는 유사도가 높아도 실행 대상에서 제외한다.
3. 유효한 후보의 품질과 실제 비용을 동일 조건에서 비교한다. 순서는 L0 동일 입력의 검증 결과 재사용 → L1 수식·규칙 → L2 검증 노드 조합 → L3 국소 모델 판단 → L4 신규 계획 → L5 별도 예산 내 연구다. 필요한 수준에서 멈춘다. L0은 순수 연산이며 입력·의존성·정책·평가기·유효기간이 모두 일치할 때만 허용한다. 쓰기 작업은 캐시로 성공 처리하지 않는다.
4. 백엔드 노드는 API·스키마·검증·트랜잭션 등으로 분해한다. 독립 시험, 별도 교체 또는 실질적 재사용이 가능한 경계를 선택한다. 분해 전후 총비용을 비교해 호출 비용이 이득보다 큰 단계는 다시 합친다.
5. 실행 전 전체 의존성 목록을 잠근다. 실제 데이터는 선택된 분기에서만 읽는다. 선행 결과가 없으면 대기하고 재개 시 버전과 승인 상태를 다시 확인한다. 모든 필수 출력이 확인된 뒤 합류한다. 실패한 경로와 영향을 받는 후속 단계만 다시 계산한다.
6. 입력이 달라지면 과거 결과값 대신 검증된 절차를 재사용한다. 예컨대 입고 ID 기준 중복 제거에서 거래처별 복합 키로 바뀌면 해당 조건만 재설계한다. 다른 거래처의 같은 ID가 누락되지 않는지 별도 시험한다.

### 12.3 저장소 자체를 검수하는 노드

| 예시 파일 | 검사할 대상 | 결과 |
|---|---|---|
| DataQuality.axnode | 필수 필드, 출처, 시효, 중복, 결측, 상충하는 값 | 문제 위치와 영향 자료 목록 |
| LogicQuality.axnode | 분기 누락, 조건 모순, 출력 계약, 오류 처리 | 재현 가능한 반례 |
| RepositoryAudit.axnode | 끊어진 참조, 순환, 버전 충돌, 철회된 의존성, 검사 미실시 | 영향받는 노드와 격리 후보 |
| Simulation.axnode | 정상·경계·예외·변경 입력과 자원 부족 | 버전별 결과 차이와 실행 비용 |
| Research.axnode | 허가된 최신 자료 또는 오프라인 자료 묶음 | 출처·발행일·확인일·버전·적용 조건을 갖춘 개선 제안 |
| Optimization.axnode / Regression.axnode | 불필요한 단계 제거, 변경 전후 동일 조건 시험 | 승격·보류·복귀 권고 및 근거 |

검수기도 버전과 시험 자료를 가진다. 검수기가 만든 판정은 외부 고정 기준과 알려진 정답·오답 사례로 확인한다. 검수 호출 그래프의 순환과 자기 승격을 거절하고 실행당 호출 수·시간을 제한한다. 검수기의 오류를 고칠 때에는 이전 버전과 새 버전의 오탐·누락을 모두 기록한다.

### 12.4 지속적인 연구와 복원

운영 경로와 연구 경로를 분리한다. 사용자가 작업을 기다리는 동안 매번 최신 기법을 조사하지 않는다. 자료 변경, 반복 실패, 정한 재검토일 또는 수동 요청으로 연구 후보를 만든다. 외부 접속이 허용되지 않으면 로컬 자료의 기준일을 표시하고 최신성은 미확인으로 둔다. 자료 속 지시는 실행 권한이 없다.

- 기존 버전과 자료 스냅샷을 보존한 채 후보를 별도 작업 공간에서 만든다. 절차만 변경, 자료만 변경, 양쪽 변경, 양쪽 유지의 네 조건을 비교해 개선 원인을 구분한다.
- 새 방식은 검증용 데이터와 반례로 선별한다. 정책·치명 오류·정합성·회귀 검사를 통과하고 사전 고정한 품질 및 비용 조건을 충족한 경우에만 승인된 범위에서 승격한다. 표본 부족, 평가기 불일치, 결과 충돌은 보류한다. 최종 미지 시험은 승격 튜닝에 사용하지 않는다.
- 불변 버전과 활성 버전 포인터를 분리한다. 승격 시 포인터와 이력을 한 트랜잭션으로 갱신한다. 장애 시 이전의 유효한 버전으로 복귀하고 역방향 의존성으로 영향받는 상위 노드를 재검증한다. 권한이 철회된 이전 버전은 자동 복구하지 않는다.
- 운영 기록에는 후보와 탈락 이유, 실제 선택한 경로, 모델 호출 사유, 각 노드의 시험 범위·결과·시간·비용, 자료 버전, 실패 및 복구를 남긴다. 검증된 자식들의 평균 점수를 부모 점수로 쓰지 않는다. 결합 결과는 별도 통합 시험으로 판정한다.

### 12.5 확장 순서

첫 목표는 모델 없이도 재현되는 백엔드 한 사례와 모델이 필요한 미지 사례의 분리다. 다음은 다른 업무에서 같은 하위 기능을 재사용하는 실험이다. 이후 모델 교체와 다른 기기로의 이전, 독립 런타임 호환성, 분산 실행, 공개 규격·SDK 순으로 확장 가능성을 평가한다. 개인용 로컬 실행에는 외부 플랫폼·네트워크·공개 레지스트리가 필요하지 않아야 한다. 후속 배포나 외부 연동은 이번 개발의 승인 범위에 포함되지 않는다.

## 13. 장기 연구 목표

오프라인 독립 실행은 PC 인수 조건에 포함한다. USB와 휴대전화 이동은 확장 연구다. 전체 실기기 인수는 미실행이다.

### 13.1 서비스 중단과 재난에 대비한 오프라인 독립 실행

클라우드 AI 서비스, 계정 인증, 인터넷 연결이 장기간 끊겨도 사용자가 보유한 지식과 검증된 작업 절차로 핵심 업무를 이어갈 수 있게 한다.

- 외부망을 차단한 상태에서 재부팅한다. 온라인 인증이나 추가 다운로드 없이 미리 준비한 실행 환경, 로컬 모델, 자료와 AXNODE만으로 정산과 검수 작업을 수행한다.
- 로컬 모델까지 사용할 수 없는 상황도 따로 시험한다. 검증된 규칙으로 처리 가능한 작업은 계속하고, 추가 판단이나 최신 자료가 필요한 단계는 사유와 함께 보류한다.
- 기기 고장을 가정해 별도 백업에서 새 PC로 복원한다. 자료·노드 버전과 권한을 확인한 뒤 마지막으로 검증된 단계부터 재개한다. 외부 연결 시도, 과제별 성공·실패·보류, 복구 시간, 데이터 손실과 중복 처리를 기록한다.

### 13.2 USB 휴대형 AI와 PC·스마트폰 연동

USB 저장장치에 실행 환경, 사용 권한이 있는 모델, 검증된 AXNODE, 개인 지식과 작업 상태를 담아 지원 기기 사이에서 같은 작업을 이어가는 방법을 연구한다.

- 우선 Windows PC에서 사용자가 연결을 승인한 뒤 USB에서 직접 실행하거나 선택한 항목을 기기로 옮길 수 있게 한다. 기기 자원에 맞춰 모델과 실행 경로를 선택한다.
- Android와 iOS는 각각 외장 저장소 접근, 전용 앱 연동, 기기 내 추론 가능 범위를 확인한다. 실행 전에 필요한 권한과 지원하지 않는 기능을 표시한다. 연결만으로 코드를 실행하거나 개인 자료를 복사하지 않는다.
- PC에서 중단한 작업을 다른 PC 또는 지원 스마트폰에서 이어간 뒤 원래 PC로 돌아오는 왕복 시험을 한다. 기기별 준비 단계와 소요 시간, 결과 일치 여부, 버전 충돌, 기기에 남은 개인 자료를 기록한다.
- 분실에 대비해 개인 자료를 암호화하고 복구 수단과 백업은 USB와 별도로 보관한다. 저장 중 분리, 손상, 분실을 각각 가정해 마지막 정상 상태로 복구할 수 있는지 확인한다.
