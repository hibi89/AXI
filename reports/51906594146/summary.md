# S09·S12·S13·S19·S20 · AXNODE 실행 전 대조와 승인 복원 후 재현

2026-12-26 15:07 KST · [Actions](https://github.com/hibi89/AXI/actions/runs/51906594146) · [측정값](samples.json) · [사전 기준](https://github.com/hibi89/AXI/blob/81a6716ecb03d7e0be07e7cc9b6ae14bf5d91ed9/docs/offline/node-preflight-v1.md)

- 소스 fef6b197860bea641fa3cb85009d81e39d1a2af8
- ZIP과 시험 cec984a39625bcc24171b13da315918cde322b63
- SHA-256 983af89313ad1308bc9bfcf5529a1ea069283e2f771fdf5e8d1722ae7d4ada47
- ubuntu-24.04 287건 통과·31건 생략, windows-2022 317건 통과·1건 생략

## 이동한 패키지의 결과

|작업|프로필|빈 환경|복원 후 결과|모델 호출|철회 뒤 실행|
|---|---|---|---|---:|---|
|settlement|axi-settlement-v1|missing_workspace|원본과 일치|0|HOLD|
|cart|axi-transform-v1|missing_workspace|원본과 일치|0|HOLD|

[ZIP 시험](../../tests/test_node_preflight_bundle.py)은 압축본과 구성 파일을 대조하고 Python 소켓과 하위 프로세스 이벤트를 차단한 명령을 각각 새 프로세스에서 실행했다. 같은 호스팅 실행기의 서로 다른 폴더를 사용했다. 파일만 옮긴 경우 validate는 UNASSESSED, preflight는 HOLD를 반환하고 작업공간을 생성하지 않았다. 승인한 스냅샷을 복사하고 빈 폴더에 복원한 다음 출발 폴더 이름을 변경했다. 복원한 위치에서 실행 전 대조 전후의 작업 기록을 비교하고 두 계산의 결과물 해시가 원래와 같은지 확인했다. 권한 철회 후 실행은 결과물 없이 보류됐다.

[소스 시험](../../tests/test_node_preflight.py)은 동반 파일 누락, 버전 정보 오류, 해시 불일치, 손상된 파일 및 승인 이력, 이동 승인 전 작업공간과 이전 버전 복귀를 검사했다. Windows 작업대에서도 승인 대조를 실행하고 철회 전후 판정을 확인했다.

## 재현과 범위

Python 3.11에서 `python -I -m unittest discover -s tests -p "test_node_preflight*.py" -v`로 재현한다. MATCH는 현재 작업공간에서 두 파일과 활성 승인 기록을 대조한 결과다. 입력의 적합성이나 정답을 보장하지 않는다. 검증된 절차의 합성 사례를 재현한 결과이므로 실제 모델의 성능 지표가 아니다.
