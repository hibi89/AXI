# AXI implementation & acceptance queue
P0 설계만 기록된 상태. 아래 SWU는 제안된 구현 단위이며 실제 코드 및 최소 검사 통과 후 IMPLEMENTED_UNVERIFIED. 프로젝트별 phase gate와 현재 사용자 지시 우선. 공식 가중률 UNASSESSED. 브랜치 `dev/axi-v1`에서 구현하고 main 병합은 사용자 GO.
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
