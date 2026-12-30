# AXI implementation & acceptance queue

**2026-12-30 · [설계 v1.2](ULTIMATE_BLUEPRINT.md)**　다음 개발은 DEMO-A이다. 두 번째 프로젝트의 최종 결과에서 거꾸로 추적해 선택·수정·복구·경험 전이를 한 사본에서 연결한다. APP03-03은 이 시연의 선택 시험이다. 기존 번호와 의존성은 증거 추적과 실제 인수에 사용한다.

아래 표는 P0 당시의 기준선이다. 현재 상태는 [검증 기록](../STATUS.md)을 따른다. 아래 SWU는 제안된 구현 단위이며 실제 코드 및 최소 검사 통과 후 IMPLEMENTED_UNVERIFIED. 프로젝트별 phase gate와 현재 사용자 지시 우선. 공식 가중률 UNASSESSED. 브랜치 `dev/axi-v1`에서 구현하고 main 병합은 사용자 GO.
| SWU | 기능 | 의존성 | 실제 수용 증거 |
|---|---|---|---|
| S01 | Python native package, doctor/CLI, config, .gitignore | - | Python 3.11 install, CLI, offline smoke, no secrets |
| S02 | TaskSpec/requirements/approvals schema, typed validation | S01 | valid spec roundtrip, invalid/unknown hard gate |
| S03 | SQLite migrations, artifact store, append-only receipt | S01 | concurrent read, atomic commit, interrupted write recovery |
| S04 | isolated workspace & capability broker | S02,S03 | path escape, symlink/reparse point, forbidden exec, original unchanged |
| S05 | local Ollama adapter, usage/error/timeout, budget | S02,S04 | fake protocol and actual model if available; distinction |
| S06 | baseline solver with structured plan, scratch code, tools | S03,S04,S05 | backend task runs end-to-end, failed output logged |
| S07 | evaluator framework/hidden oracle/critical gates | S02,S03,S04 | wrong/passing/refusal artifacts scored correctly |
| S08 | backend benchmark fixture corpus and baseline report | S06,S07 | split hashes, complete results, reproducible run |
| S09 | experience schema, immutable registry, version states | S02,S03 | search/promotion/revocation policy, history |
| S10 | candidate extraction, condition classifier, trace redaction | S06,S07,S09 | extract from real run, mismatch and PII check |
| S11 | experience search/compatibility/routing | S09,S10 | promoted hit, hard-filter miss, fallback |
| S12 | AXNODE original format adapter, inspect/validate, fixture | S04,S09 | roundtrip, malformed file/fuzz, compatibility evidence |
| S13 | typed safe opcode runner + resolver | S04,S12 | allowlist, hash-bound reference, safe denied ops |
| S14 | DAG lazy scheduler/checkpoints/join/limits | S03,S12,S13 | branch/join, crash recovery, retry, bounded memory |
| S15 | experience compiler + AXNODE export | S07,S10,S11,S14 | original vs compact differential, held-out + negative, rollback |
| S16 | AXI full route and learning loop | S08,S11,S15 | cold→warm reuse, failed branch replan, stale detection |
| S17 | benchmark runner B0–B5, cost aggregation, profiles | S08,S16 | fair paired comparison, all failures preserved |
| S18 | expand suites FE/research/QA/workflow & adapters | S17 | one real end-to-end per family and full suite report |
| S19 | localhost/native UI, queue, trace, AXNODE inspector, comparison | S14,S17 | essential flows, pause/cancel, no fabricated scores |
| S20 | packaging, Windows setup/rollback, operator handoff | S18,S19 | native install, no required Docker/WSL/VM, migration |
Allowed paths initially src/, tests/, fixtures/, benchmarks/, docs/, pyproject.toml, .gitignore, .github/workflows/ (free/permissions read-only), STATUS/HANDOFF. No other repository writes. Data and runtime output .axi/ gitignored.
## P2 gates
G1 unit/type/lint/full CI build and functional regression; G2 security/adversarial/fuzz, crash recovery, approval tests, data loss prevention; G3 AXNODE compatibility and dynamic graph; G4 benchmark protocol independent scoring, complete paired arm results and reports; G5 actual Windows/GTX1050Ti native installation, resource/long-run/recovery acceptance; G6 actual FE/user flow, app export; G7 independent technical/research audit, exact source SHA. Any missing environment is NOT_RUN, not PASS. P3 independent audit separate from own tests. P4 owner verifies and decides final acceptance.
## Implementation priority
Start S01–S04; S05–S08 baseline before clever optimization. In parallel only independent tool reads or tests unless explicitly authorized team work/isolated branches. S09–S16 demonstrate improvement before broad scope. S17–S20 expand and deliver. Cloud first; target PC at final acceptance. Real status/next READY after each meaningful code wave.

## v1.1 추가 수용조건

기존 20개 SWU와 의존성을 유지한다. 각 행은 해당 단계의 단위 시험과 통합 후 회귀 시험에 연결한다. 선행 단계에서는 인터페이스를 고정하고 실제 결합은 의존성이 갖춰진 뒤 확인한다.

| 대상 | 반드시 재현할 검사 |
|---|---|
| S02–S04, S09 | 논리 ID·별칭·자료·기능·평가 버전을 분리한다. 동명 노드 두 개가 공존하고 데이터가 바뀌어도 이전 실행을 복원한다. 권한 철회 시 복원 실행은 거절한다. |
| S05–S08, S11 | 동일 요청, 입력만 변경, 정책 변경, 미지 조건을 구분한다. 결정적 경로의 모델 호출 0건과 미해결 경로의 실제 호출 또는 보류 사유를 영수증에서 확인한다. |
| S10–S15 | 백엔드 검색, 하위 기능 선택, 지연 로딩과 합류를 실행한다. 선택되지 않은 자료를 읽지 않고 변경된 의존성의 영향 범위만 재계산한다. |
| S16 | 실패를 재현하고 개선 후보를 격리한다. 승격 중 강제 중단해도 활성 버전과 이력이 일치하며 이전 유효 버전으로 복귀한다. |
| S17–S18 | 자료와 절차의 두 버전씩 네 조합을 같은 입력에서 시험한다. 기법별 비용과 품질을 보고하고 모듈 분할 전후의 전체 비용도 비교한다. |
| S18 | 저장소 검수 노드로 단절 참조·시효 만료·버전 충돌·순환·미검증 항목을 찾는다. 오탐·누락을 대조하고 자기 승격을 거부한다. 연구 노드는 날짜와 출처가 있는 로컬 자료로 시험한다. |
| S19–S20 | 검색창에서 백엔드.axnode를 찾아 조건·이력·검수·비용을 확인한다. 결과물과 실행 기록을 내보내고 다른 깨끗한 작업공간에서 의존성 누락을 설명하거나 동일 결과를 재현한다. |

최종 통합 보고에 모델 호출을 줄였지만 총비용이 늘어난 사례와 잘못된 재사용을 거절한 사례를 포함한다. 발생하지 않은 사례는 미관측으로 기록한다. 같은 모델과 예산에서 비교하고 최종 미지 시험은 고정한다.
