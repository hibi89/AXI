# S05·S19·S20 · 설치된 로컬 모델 조회 및 선택

2026-12-26 14:27 KST · [Actions](https://github.com/hibi89/AXI/actions/runs/51902524088) · [측정값](samples.json) · [시험 기준](https://github.com/hibi89/AXI/blob/830d7f16280edf38ed77d4bcaa63ffbff46f7cd0/docs/offline/inventory-v1.md)

- 소스 2499ce2729b7bc236fe66a195e49ee17486837ba
- ZIP 및 시험 f17f0c245560d9c8cbf81db48da229f639c6b616
- SHA-256 191bd90cc5ee602ff6631ec3ebc7550f8953b9e905f0664623557fde1274e64a
- ubuntu-24.04 263건 통과·28건 생략, windows-2022 291건 통과

## 시험 누락 수정

[최초 소스 검사](https://github.com/hibi89/AXI/actions/runs/51902285076)에서 새 시험 파일 이름이 기존 파일과 겹쳐 기존 7건이 빠졌다. 최초 결과는 합격 근거에서 제외했다. 이전 커밋의 [원본](../../tests/test_inventory.py)을 복구하고 새 시험은 별도 파일로 옮겼다. 최종 실행은 종전 286건과 신규 5건을 모두 포함한다.

## 시험 방법

Python 3.11에서 `python -I -m unittest discover -s tests -p "test_inventory*.py" -v`로 재현한다. [소스 시험](../../tests/test_inventory_picker.py)은 목록 조회와 단일 모델 검사 결과를 대조한다. [ZIP 시험](../../tests/test_inventory_bundle.py)은 압축 파일과 구성 파일의 해시를 대조한 뒤 새 프로세스에서 local-models를 실행한다. HTTP 응답은 모의했으며 소켓 이벤트를 금지했다. 실행마다 루프백 GET /api/tags 한 건만 요청했다. 생성 요청 0건, 추출 폴더에 추가된 파일 0개다.

|ZIP 조건|후보 수 또는 보류 사유|
|---|---|
|mixed|2|
|reverse|2|
|empty|empty_inventory|
|excluded|no_local_candidates|
|offline|unavailable|
|timeout|timeout|
|invalid|invalid_inventory|
|large|inventory_too_large|

정상 후보가 둘인 혼합 목록은 순서를 뒤집어도 두 이름과 고정값이 일치했다. 중복 이름, 원격 경로, 메타데이터 오류는 제외했다. Windows 창에서는 자동 조회와 자동 선택이 없는지, 실패 후 목록 및 선택값이 지워지고 미전송 질문은 유지되는지, 모델이 바뀌면 전송 전에 보류하는지 검사했다. 창 시험은 소스로 실행했고 ZIP은 명령줄에서 확인했다.

설치 목록은 서버가 보고한 메타데이터다. 실제 파일 전체를 AXI가 직접 해시한 결과가 아니다. 실제 로컬 모델의 응답, GPU 메모리 적합성, 물리 망 분리는 미검증이다.
