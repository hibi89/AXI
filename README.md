# A×I | AXI

**[Codex 전달문 · AXI v1.1](CODEX_START.md)** — AXI 개발 중 ‘깃헙 한번 확인해봐’라는 요청을 받으면 이 문서를 먼저 읽고 원격 dev/axi-v1의 최신 상태에서 작업을 이어간다.

**Artificial × Intelligence**  
**Multiply Intelligence, Minimize Computation.**

개인 독립 연구 프로젝트. 작은 로컬 모델·CPU 연산·검증된 경험·실행 프로그램을 조합해 문제 해결의 품질을 높이고 반복 추론을 줄인다. ×는 연구 철학이며 수학적으로 보장된 성능 배율이 아니다.

## 연구 질문
Windows 11 Pro, GTX 1050 Ti 4GB, RAM 16GB, Python 3.11, 로컬 Ollama Qwen3-4B-Instruct 환경에서 경험 기반 판단 재사용, 동적인 연산 배분 및 AXNODE 섹터 실행을 결합하면 클라우드 고성능 AI에 얼마나 접근할 수 있는가? 최초 해법의 발견 비용까지 포함해서 검증한다.

## 개발 시작
[클라우드 개발 인수인계](HANDOFF.md) · [실험과 납품 절차](docs/CLOUD_RUNBOOK.md) · 작업 브랜치 `dev/axi-v1`

## 설계 문서
- [최종설계 v1.1](docs/FINAL_BLUEPRINT.md) — 연구 목표, 아키텍처, 데이터·프로토콜, UI·안전, 실행 단계
- [AXNODE 접속 규격](docs/AXNODE_CONTRACT.md) — 기존 A안 존중, 경험 패키지 및 지연 실행 계약
- [실험 설계](docs/EXPERIMENT_PROTOCOL.md) — 분야별 채점표, 블라인드 비교, 성능 기준, 클라우드/실기기 분리
- [구현·검증 큐](docs/IMPLEMENTATION_PLAN.md) — 기능 단위, 의존성, 인수시험
- [AGENTS](AGENTS.md) · [HANDOFF](HANDOFF.md) · [STATUS](STATUS.md)

## 상태
2026-12-25 KST. P0 설계 v1.1 기준선. AXI 신규 구현 0/20 SWU, 제품 검증 0건, 실기기 및 모델 비교 NOT_RUN. GPT-6.3 Astra급은 연구 목표, 실증된 능력 아님. 개인 연구 전용, 유료 API·공개 배포·타 저장소 변경은 범위 밖.

