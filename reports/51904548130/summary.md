# S05·S19·S20 · 오프라인 복원과 왕복 이동 전 원본 변경 검사

2026-12-26 14:48 KST · [Actions](https://github.com/hibi89/AXI/actions/runs/51904548130) · [측정값](samples.json)

- 소스 6ce4908bdeb32dcfe69904531b60000f41afcb1f
- ZIP 및 시험 d4995a5eda682cd7ad887597ca699fbf6d692f87
- ZIP SHA-256 59577cce895586d27f11154aa7587a2693911e23a55711d6ccb88ca71395ff27
- ubuntu-24.04 273건 통과·29건 생략, windows-2022 302건 통과

## 조건과 관측

[첫 이동 절차](https://github.com/hibi89/AXI/blob/c331ef22aa9433fb2882a7532d8b9fb22e1342bc/docs/offline/carry-v1.md) · [첫 실행](https://github.com/hibi89/AXI/actions/runs/51904076388) · [왕복 조건](https://github.com/hibi89/AXI/blob/d397d08a2da077b13e3e51cd416c72411605d596/docs/offline/departure-v1.md)

모든 시간은 밀리초로 소수점 첫째 자리까지 표시한다. 명령별로 Python을 새로 시작한 시간이 포함된다. 원본 대조는 최초 두 번의 관측값이다. 복원 시간에는 별도 매체 복사 및 사전 검증이 들어가지 않는다.

|실행기|첫 이동 복원|왕복 중 이동 복원|원본 대조 1 / 2|복귀 복원|
|---|---:|---:|---:|---:|
|ubuntu-24.04|162.2|159.1|160.9 / 161.5|165.2|
|windows-2022|201.5|171.9|178.1 / 192.3|190.6|

[첫 이동 시험](../../tests/test_carry_recovery.py)은 AXI-1c5f2cf.zip을 사용했다. 원래 위치를 이름 변경 후 참조하지 않고 기본 작업 다섯 건을 이동 전후에 확인했다. 백업에 파일을 하나 추가하면 snapshot_contents_changed로 복원을 거부했다. 정상 복원 후 접수된 작업은 한 번만 완료했고 이전과 같은 결과를 얻었다. 옮긴 한국어 문서의 한 숫자를 바꾸면 inputs_changed로 재확인이 보류됐다.

[왕복 시험](../../tests/test_departure_bundle.py)은 AXI-6ce4908.zip을 사용했다. 원본에 두 번 대조해 UNCHANGED를 확인했다. 파일을 추가하면 보류했고 제거한 뒤 다시 일치했다. 원래 작업공간의 권한이 같은 상태에서 작업을 하나 더 접수하니 departure_contents_mismatch로 보류했다. 기존 폴더 복원은 workspace_exists로 막았다. 별도 폴더로 승인 복원했고 2세대에서 3세대로 바뀌었다. 복귀한 완료 기록이 이동한 위치의 기록과 같고 원본 파일 해시가 유지됐다. [단위 시험](../../tests/test_snapshot.py)에서는 WAL에 새 작업이 있는 경우, 권한 변경, 별도 파일 수정과 삭제, 검증 실패 시 임시 폴더 정리를 확인했다.

## 재현과 한계

Python 3.11에서 `python -I -m unittest discover -s tests -v`로 재현한다. 두 시험 모두 같은 호스팅 실행기 안의 한국어 경로를 사용한다. 시험용 명령은 소켓 및 하위 프로세스 이벤트를 차단했다. Python 실행기는 공유했다. 실기기 간 연결, 암호화 저장, 강제 분리 내구성, 실제 망 분리와 실모델은 미검증이다. 측정값을 USB 전송 속도로 해석할 수 없다.

원본 대조는 특정 시점의 내용 일치만 확인한다. 복귀본이 최신인지 확인하거나 분기된 작업을 병합하지 않는다. 사본과 권한 확인값은 분리 보관하고 현재 권한을 별도 검증한다.
