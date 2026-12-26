# AXI 개발 재개 · 2026-12-26 22:50 KST

**[다음 한 건](backlog/LOG.md) · [409개 세부 작업과 선행 관계](backlog/README.md)**

**[최종 목적물 설계도](ULTIMATE_BLUEPRINT.md) · [첫 개발 과제와 시험 자료](FIRST_MISSION.md)**

[마감 기록](CLOSE_2026-12-26.md) · [연구용 AXI-c2ad53a.zip](../packaging/AXI-c2ad53a.zip) · [검사와 한계](../reports/51955560403/summary.md) · [다음 작업](NEXT_STEPS.md) · [실험 목록](EXPERIMENT_INDEX.md)

dev/axi-v1에서 개발을 멈췄다. windows-2022 513건 통과·1건 생략, ubuntu-24.04 437건 통과·77건 생략. [20시 10분 인계](RESUME_2010.md)와 [21시 점검](REVIEW_2100.md)은 당시 기준이다.

1. 최신 원격 HEAD와 [인계](../HANDOFF.md), [지침](../AGENTS.md), [설계](FINAL_BLUEPRINT.md), [클라우드 절차](CLOUD_RUNBOOK.md)를 확인한다. 사용자 PC에서 개발하거나 시험하지 않는다.
2. [이전 ZIP의 60분 복구 시험](../reports/51951347549/endurance.md)을 확인했다. 다음 개발은 R4 통합 후보와 [공개 시험](FIRST_MISSION.md)으로 시작한다. 소스와 패키지의 검사 생략 항목을 구분한다.
3. SHA-256은 `8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25`다. 실행 안내와 해시를 대조한다. 이전 [휴대 폴더 기준본](../reports/51953550425/summary.md)은 실행 판정 수정 전이다. 이전 환경을 복원할 때 원본과 작업 폴더를 분리한다.

## 연구용 ZIP을 다시 확인하는 방법

허가된 별도 환경의 빈 폴더에서 [실행 안내](../packaging/OFFLINE.md)를 따른다. 위 ZIP에는 Python 런타임과 모델 가중치가 없다. Python 3.11과 Windows 화면용 Tk를 먼저 준비해야 한다. 이 절차는 사용자 노트북에서 실행하라는 지시가 아니다.

```powershell
python -I -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('AXI-c2ad53a.zip').read_bytes()).hexdigest())"
```

해시가 위 값과 같으면 새 폴더에 풀고 그 폴더에서 실행한다.

```powershell
python -I axi.pyz doctor
python -I axi.pyz ui
```

자동 선택을 켜고 모델 ID를 비운 뒤 `fixtures/settlement.json`을 열어 실행한다. 중복 제거 후 합계 150을 확인한다. 자료를 옮길 때는 [휴대 폴더 준비](offline/PORTABLE.md)와 [복원 절차](COLD_RESTORE.md)를 먼저 대조한다. 원본을 덮어쓰지 않는다.

## 최종 목표와 미확인 조건

Windows 11 Pro, GTX 1050 Ti 4GB, RAM 16GB에서 외부 서비스가 중단돼도 개인 업무를 처리하는 독립 에이전트가 목표다. [오프라인 기본 인수](offline/ACCEPTANCE.md)와 [S01~S20 및 G1~G7](NEXT_STEPS.md)을 별도로 판단한다. 실제 로컬 모델, 목표 GPU·장시간 구동, 외부망 차단 후 재부팅, 물리 USB·모바일, 독립 기술·연구 감사 및 분야별 고성능 모델 비교는 아직 완료되지 않았다. 공식 완성률이나 확정 남은 시간은 산정하지 않았다.
