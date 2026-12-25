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
