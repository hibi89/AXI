# A×I | AXI

## 2027-01-02 · AXI 0.9.1 개인 작업실

[Windows x64 ZIP · 13.24 MB](https://github.com/hibi89/IL-LABS-VonNeumann/raw/7f5f5db7731c32d534cc9c74cd68f7ef17278164/desk-dist/0.9.1/AXI-Windows-x64.zip) · [설치와 첫 업무](desk-dist/README.md) · [검증 기록](reports/53183440785/summary.md) · [AX ZERO 1.7 평가](reports/53177628252/summary.md)

압축을 모두 풀고 **AXI.exe**를 실행합니다. 시작 메뉴 등록은 **Install.cmd**를 사용합니다. 표 검산과 정산, 문서 교체, 제한된 Python 식 수정은 모델 없이 가능합니다. CPU용 4B 모델은 선택 시 별도로 약 2.51 GB를 받습니다. 서명하지 않은 연구판입니다.

---

**[AXI 속도 연구실](docs/speed/README.md)** · [실험 이력](docs/speed/LOG.md) · [새 회차 양식](docs/speed/TEMPLATE.md)

2027-01-01 22시 18분 KST · [AX ZERO 1.2 실행 ZIP](https://github.com/hibi89/IL-LABS-VonNeumann/raw/1df0505c6e4b72708059811307f11438f0870493/zero-dist/AX-ZERO.zip) · [사용법](zero-dist/README.md) · [R029~050 결과와 한계](docs/speed/ZERO.md)

`research/axi-speed`에 공통 오답을 찾아 교정하는 오프라인 계산 도구와 검증 기록을 추가했다. ZIP을 풀고 **AX-ZERO.html → 4B 공통 오답 재현**을 누르면 세 식이 모두 105로 틀린 문제를 6세트로 바로잡는다. 제품 개발판의 다음 순서는 P123이다. 아래는 분기 당시 제품 기록이다.

**[Codex 전달문 · AXI v1.2](CODEX_START.md)** — AXI 개발 중 ‘깃헙 한번 확인해봐’라는 요청을 받으면 이 문서를 먼저 읽고 원격 dev/axi-v1의 최신 상태에서 작업을 이어간다.

**Artificial × Intelligence**  
**Multiply Intelligence, Minimize Computation.**

개인 독립 연구 프로젝트. 작은 로컬 모델·CPU 연산·검증된 경험·실행 프로그램을 조합해 문제 해결의 품질을 높이고 반복 추론을 줄인다. ×는 연구 철학이며 수학적으로 보장된 성능 배율이 아니다.

## 지금 만드는 제품 · 2026-12-30

**인터넷이 끊겨도 내 PC에서 프로그램을 고치고, 시험하고, 안전하게 되돌릴 수 있는 개인용 AI**를 목표로 한다. AXI는 독립 실행을 우선한다. 다른 제품의 설치나 통합 일정은 완성 조건에 넣지 않는다.

- [완성 기준](docs/ULTIMATE_BLUEPRINT.md) · [현재 검증 범위](STATUS.md) · [개발 인계](HANDOFF.md)
- [제품 5종과 기기별 구상](docs/PRODUCTS_AND_DEVICES.md) · 4B 예상 사양과 휴대 방식, 실기기 시험 계획
- **[AXI 오프라인 MVP 받기](https://github.com/hibi89/IL-LABS-VonNeumann/raw/de4d81d1bbf60d0c0b10fc3a036c996a920f65a6/mvp-dist/AXI-MVP.zip)** · [실행 방법](MVP.md) · [검증 기록](reports/52701717516/summary.md)
- Windows에서 Python 3.11 이상이 설치돼 있으면 ZIP 전체를 풀고 `AXI-MVP.cmd`를 실행한다. 합성 사례의 변경 비교와 복구 결과를 로컬 HTML로 확인할 수 있다.
- 이 판본은 정해진 요청으로 합성 프로그램 두 개를 다루는 연구용 MVP다. 실모델·GPU·범용 프로젝트 편집은 미검증이다. [기존 ZIP과 이력](docs/backlog/LOG.md)은 별도로 보존한다.

## 연구 질문
Windows 11 Pro, GTX 1050 Ti 4GB, RAM 16GB, Python 3.11, 로컬 Ollama Qwen3-4B-Instruct 환경에서 경험 기반 판단 재사용, 동적인 연산 배분 및 AXNODE 섹터 실행을 결합하면 클라우드 고성능 AI에 얼마나 접근할 수 있는가? 최초 해법의 발견 비용까지 포함해서 검증한다.

## 완성까지의 경로

**[다음 한 건](docs/backlog/LOG.md) · [409개 세부 작업과 선행 관계](docs/backlog/README.md)**

**[최종 목적물 설계도](docs/ULTIMATE_BLUEPRINT.md) · [첫 통합 시험과 합격 조건](docs/FIRST_MISSION.md)**

첫 목표는 한 문장으로 맡긴 입고 프로그램의 결함을 재현하고, 수정·검증·승인·복귀까지 마친 뒤 검증된 절차를 다른 프로젝트에 적용하는 것이다. [공개 시험 자료](docs/settlement_cases.v1.json)는 개발용 예제다.

## 개발 시작
[클라우드 개발 인수인계](HANDOFF.md) · [실험과 납품 절차](docs/CLOUD_RUNBOOK.md) · 작업 브랜치 `dev/axi-v1`

## 설계 문서
- [최종설계 v1.2](docs/FINAL_BLUEPRINT.md) — 연구 목표, 아키텍처, 데이터·프로토콜, UI·안전, 실행 단계
- [AXNODE 접속 규격](docs/AXNODE_CONTRACT.md) — 기존 A안 존중, 경험 패키지 및 지연 실행 계약
- [실험 설계](docs/EXPERIMENT_PROTOCOL.md) — 분야별 채점표, 블라인드 비교, 성능 기준, 클라우드/실기기 분리
- [구현·검증 큐](docs/IMPLEMENTATION_PLAN.md) — 기능 단위, 의존성, 인수시험
- [AGENTS](AGENTS.md) · [HANDOFF](HANDOFF.md) · [STATUS](STATUS.md)

## 개발 브랜치의 현재 상태

**[현재 상태와 실행본](docs/RESUME.md) · [다음 작업 S01~S20](docs/NEXT_STEPS.md) · [실험 기록 색인](docs/EXPERIMENT_INDEX.md)**

[12월 26일 마감](docs/CLOSE_2026-12-26.md) · [검증한 AXI-c2ad53a.zip](packaging/AXI-c2ad53a.zip) · [회귀 결과](reports/51955560403/summary.md) · [오프라인 준비](packaging/OFFLINE.md)

Python 3.11과 Windows 화면용 Tk를 별도로 준비한다. ZIP에는 모델 가중치가 없다. [21시 점검](docs/REVIEW_2100.md)은 이전 기록이다.

Python 3.11 기반 연구용 실행본이 있다. [최신 검증 기록](STATUS.md)에서 사용 중인 ZIP과 소스 버전을 대조할 수 있다. 실험은 공개 가능한 합성 입력으로 진행했다. 독립 검수, 실제 로컬 모델 비교, GTX 1050 Ti 4GB 환경의 인수 시험은 남아 있다.

### 오프라인으로 처음 실행하기

1. [실행 안내](packaging/OFFLINE.md)에 따라 해당 버전 압축본의 SHA-256을 확인하고 새 폴더에 푼다. Windows 작업대는 Python 3.11의 tkinter가 필요하다.
2. 압축을 푼 폴더에서 `python -I axi.pyz doctor`와 `python -I axi.pyz ui`를 실행한다.
3. **자동 선택**을 켜고 모델 ID를 비워 둔다. **명세 열기**로 `fixtures/settlement.json`을 선택한 뒤 **실행**과 **결과**를 누른다. 중복 제거 후 합계는 150이다.
4. `fixtures/frontend.table.json`을 실행하면 **표 저장**으로 HTML을 내보낼 수 있다. `fixtures/research.evidence.json`은 출처 간 주장이 달라 보류되는 예제다.

기존 작업공간은 [원장 이동과 복원 절차](docs/COLD_RESTORE.md)를 먼저 확인한다. 처음 등록할 때 원본과 백업을 구별해야 한다. 새 모델 후보는 별도 검증과 사용자 승격이 필요하다.

### 연구 기록

- [정산 실행 비용과 입력 규모](reports/51875056182/summary.md)
- [자동 선택과 명시적 모델 경로](reports/51875724721/summary.md)
- [승인 변경과 백업 복원](reports/51874551724/summary.md)

## 최초 설계 시점의 상태
2026-12-25 KST. P0 설계 v1.2 기준선. AXI 신규 구현 0/20 SWU, 제품 검증 0건, 실기기 및 모델 비교 NOT_RUN. GPT-6.3 Astra급은 연구 목표, 실증된 능력 아님. 개인 연구 전용, 유료 API·공개 배포·타 저장소 변경은 범위 밖.

