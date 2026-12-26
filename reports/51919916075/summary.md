# 오프라인 복원 두 번에 걸친 정산 실행과 승인 철회

2026-12-26 17:17 KST · [사전 조건](../../docs/offline/continuity-v1.md) · [시험 코드](../../tests/test_offline_continuity.py) · [Actions](https://github.com/hibi89/AXI/actions/runs/51919916075) · [실행별 결과](results.json)

시험 커밋 e868c6e175a62b63848ed47e39befd608e1c42a2. [연구용 ZIP](../../packaging/AXI-2bec5e5.zip) SHA-256은 b4c2d52327e6be8254c1c80ab28985e7295ef8938d1f63a972cd413d9cbc05f4이다. ubuntu-24.04 335건 통과·36건 생략, windows-2022 370건 통과·1건 생략. 이전 370개 시험을 유지했다.

## 서비스 중단 중 이동

운영체제마다 21개 CLI 프로세스를 새로 시작했다. Python 감사 훅은 소켓 이벤트와 외부 명령 실행 시 프로세스를 실패시킨다. 한글 경로의 세 폴더와 사본 폴더를 사용했다. 이동할 때마다 이전 폴더 이름을 바꾸고, 이전 폴더와 사본의 파일별 해시를 전후 대조했다.

|상황|두 실행기에서 확인한 결과|
|---|---|
|정산 노드와 부속 파일만 복사|missing_workspace, 실행 보류|
|첫 백업을 명시적으로 승인해 복원|새 권한 확인값 발급, 승인 대조 MATCH|
|대기 중이던 정산 작업 실행|AXNODE로 완료, 모델 호출 0건, 원본과 결과 해시 일치|
|승인 철회 후 새 백업에 첫 권한 확인값 사용|authority_mismatch, 작업공간 생성 안 됨|
|새 백업과 일치하는 값으로 복원|새 권한 확인값 발급, inactive_version으로 실행 전 보류|
|처음 선택한 한글 문서 재확인|두 위치에서 같은 인용 재현, 7번을 8번으로 변경하면 inputs_changed로 인용 보류|

정산 결과 SHA-256은 02411707f58f589d11aca4ba77ff518230ee3a8640520e5b218b0fc4c7bd1c1f이다. 철회 후 마지막 검사는 실행 전 대조다. 다른 장치가 철회 사실을 자동으로 받거나 이전 백업 전체의 재사용을 막는다는 뜻은 아니다. 한 클라우드 실행기 안에서 수행한 합성 시험이며 물리적 USB 이동, 망 분리 재부팅, 실제 모델 답변이나 GPU 성능은 측정하지 않았다.

    python -I -m unittest discover -s tests -p "test_offline_continuity.py" -v
