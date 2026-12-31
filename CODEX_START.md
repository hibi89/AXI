# Codex에게 전달하는 AXI 개발 지시 · 2026-12-25 KST

**2027-01-01 KST · 필수 설계 반영 · 대기 유지**　[병렬 재검증과 부분 재계산](docs/PARALLEL_RECHECK.md)을 APP03-05~06과 NODE05에서 확인한다. 피카소 제안 #1을 반영했다. 다음 개발은 기존 P123이며, 이 기능의 첫 검사는 NODE05-01a다. 구현·성능 시험은 아직 하지 않았다.

**2026-12-30 · [설계 v1.2](docs/ULTIMATE_BLUEPRINT.md)**　다음 개발은 DEMO-A이다. 두 번째 프로젝트의 최종 결과에서 거꾸로 추적해 선택·수정·복구·경험 전이를 한 사본에서 연결한다. APP03-03은 이 시연의 선택 시험이다. 기존 번호와 의존성은 증거 추적과 실제 인수에 사용한다.


AXI 개발을 맡은 Codex에게. 사용자가 이 작업에서 “깃헙 한번 확인해봐”라고 요청하면 아래 변경 사항을 반영해 개발을 계속해라. 문서 확인 후 요약만 보내고 멈추지 말고, 이미 진행 중인 코드와 검증 결과를 보존해라.

## 가장 중요한 변경

**제1원칙은 사고의 경량화다.** AX 플랫폼이 기존 해법을 검색하고, .axnode가 조건·로직·작업 순서·지연 호출·취합을 맡는다. 데이터와 실행 이력은 별도 저장소에 버전별로 보존한다. 로컬 AI는 남아 있는 판단을 맡는 선택 가능한 도구다. 자료와 해결 방식, 검수기까지 시험하고 개선하는 구조로 구현해라.

## 지금 실행할 일

1. [hibi89/IL-LABS-VonNeumann 개발 브랜치](https://github.com/hibi89/IL-LABS-VonNeumann/tree/dev/axi-v1) 원격 HEAD를 조회한다. 현재 작업이 있으면 먼저 보존하고 변경분을 비교한다. 깨끗한 작업 트리에서만 fast-forward한다. 분기한 경우 기존 변경을 보존한 채 문서 변경을 통합하고 충돌이 없는 작업을 계속한다. 강제 초기화·강제 푸시·main 병합 금지.
2. 개발 브랜치 [AGENTS.md](https://github.com/hibi89/IL-LABS-VonNeumann/blob/dev/axi-v1/AGENTS.md), [HANDOFF.md](https://github.com/hibi89/IL-LABS-VonNeumann/blob/dev/axi-v1/HANDOFF.md), [STATUS.md](https://github.com/hibi89/IL-LABS-VonNeumann/blob/dev/axi-v1/STATUS.md), [클라우드 절차](https://github.com/hibi89/IL-LABS-VonNeumann/blob/dev/axi-v1/docs/CLOUD_RUNBOOK.md)를 확인한다. [최종설계 §12](docs/FINAL_BLUEPRINT.md), [AXNODE §7](docs/AXNODE_CONTRACT.md), [개발 큐의 추가 수용조건](docs/IMPLEMENTATION_PLAN.md), [실험 규약](docs/EXPERIMENT_PROTOCOL.md)을 함께 적용한다.
3. 현재 구현과 증거를 대조한다. 이미 구현한 SWU는 추가 수용조건에서 빠진 부분만 보강한다. 최초 코드가 없으면 DEMO-A의 최소 실행부터 연결한다. 환경 준비 스크립트는 선택 사항이다. 설정만 마치고 멈추지 않는다. S01–S20 실제 구현, 시험, 결함 수정, 재검증, 패키징 및 결과 인계까지 가능한 범위를 계속 수행한다.
4. 첫 통합 시연은 백엔드 검색 → 조건 일치 → 독립 자료 참조 → 하위 노드 실행 → 검수 → 조건이 바뀐 입력에서 잘못된 재사용 거부 → 부분 재계획 → 전후 비교 → 이전 버전 복귀다. 모델 없는 시험과 실제 모델 성적을 분리한다.
5. 사용자 노트북을 사용하지 않는다. 이미 허용된 무료 클라우드에서 작업한다. 모델·GPU·Windows가 없으면 해당 시험만 미실행으로 기록한다. 유료 자원, 외부 자료 전송, 새 서비스 연동, 운영·공개 배포는 별도 승인 전 보류한다.
6. 작업 브랜치에 실제 변경과 검증 근거를 기록한다. STATUS와 HANDOFF에 이번 v1.1 반영 여부, 코드 SHA, 미충족 항목, 다음 작업을 남긴다. 후속 확인 요청에서는 이전 단계를 중복 수행하지 않는다. 사용자가 보고만 요청하거나 중지를 지시하면 그 최신 요청을 따른다.
