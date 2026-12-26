# S18·S19·S20 · 동명 문서의 인용과 선택 순서

2026-12-26 16:01 KST · [사전 기준](../../docs/offline/document-ordinal-v1.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-fd66b97.zip)

[소스](https://github.com/hibi89/AXI/actions/runs/51911926527) fd66b970ef92870e2f72c9f619ea797fbd28f96f · [ZIP 비교](https://github.com/hibi89/AXI/actions/runs/51912129029) 66f71afefd37d597b7b765045a44d7909dd4c53f

ubuntu-24.04 305건 통과·32건 생략, windows-2022 336건 통과·1건 생략. ZIP SHA-256은 8812313b9bbee97330816785a508ac995ef65d9afe138b511e74516984e0921c이다. 기존 333개 시험을 유지하고 4개를 추가했다.

## 선택 순번과 발췌 순위

두 폴더의 수첩.md 2행 1열에 각각 ‘연락처 내선 123’과 ‘비상 연락처 내선 321’을 넣었다. ‘비상 연락처’ 검색 결과는 두 번째 파일이 먼저다.

|파일 선택 순서|발췌 순위|구버전 ccfabab|이번 버전|
|---|---|---|---|
|1|2|수첩.md 2행 1열|문서 1 · 수첩.md 2행 1열|
|2|1|수첩.md 2행 1열|문서 2 · 수첩.md 2행 1열|

[ZIP 비교](../../tests/test_ordinal_bundle.py)는 운영체제별로 새 프로세스 5개에서 소켓 사용을 막고 두 버전의 결과를 확인한다. 이전 버전에서 받은 입력 확인값으로 새 버전의 원문을 재조회했다. 선택 순서를 뒤집으면 이전 확인값은 거절됐다. 뒤집힌 순서로 새로 조회하면 발췌 순위와 원문은 같고 문서 번호만 바뀌었다.

[소스 시험](../../tests/test_document_ordinal.py)에서는 첫 문서에 일치하는 내용이 없어도 두 번째 문서 481열을 정확히 표시했다. 합성 모델이 인용한 발췌 1번은 문서 2로 연결됐다. 프롬프트에 파일명과 폴더명, 문서 선택 번호를 넣지 않았다. 단일 문서 일반 문장의 기존 출력은 유지했다.

Windows 작업대는 문서 선택, 추가, 취소, 8개 초과 거절, 한국어 전송 중단 안내, 재조회와 초기화를 검사했다. 파일 대화상자의 선택과 모델 응답을 시험에서 대체했다. Ubuntu의 GUI 시험은 생략했다. 실제 모델의 인용 정확성, 물리적 망 분리, 다른 장치에서의 복원은 측정 범위 밖이다.

    python -I -m unittest discover -s tests -p test_document_ordinal.py -v
    python -I -m unittest discover -s tests -p test_ordinal_bundle.py -v
