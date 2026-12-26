# S12·S16·S20 · 로컬 모델 전송 중단과 원문 유지

2026-12-26 15:52 KST · [사전 기준](../../docs/offline/response-interruption-v1.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-ccfabab.zip)

[재현](https://github.com/hibi89/AXI/actions/runs/51910777286) c1f7537b80303f2b06bca57a80b41ca0121c1e4a · [수정](https://github.com/hibi89/AXI/actions/runs/51910978415) ccfabab9a3f089dc14f8401f53c7d736dbb6fc1d · [ZIP 재검증](https://github.com/hibi89/AXI/actions/runs/51911194685) 0dd46e534049181cbda4f1172ca391bdc5d11ea6

windows-2022 332건 통과·1건 생략, ubuntu-24.04 302건 통과·31건 생략. ZIP SHA-256은 427ad6915093953868d10c0aed805d5a29dc56aed7b8e750f93f6c4ab70b1c72이다. 두 운영체제에서 [응답 파서](../../tests/test_interrupted_answer.py)와 [압축 해제 후 CLI](../../tests/test_interrupted_bundle.py)를 검사했다. 기존 329개 시험을 유지하고 4개를 추가했다.

## 재현과 변경

합성 서버가 Content-Length에 실제 JSON보다 8바이트 큰 길이를 지정한 상태로 연결을 종료했다. 기존 코드는 첫 목록, 생성, 마지막 목록 중 어느 단계에서 끊어도 MODEL_DRAFT로 처리했다. 자료가 없는 생성에서도 같은 결과가 나왔다. JSON 자체가 끊긴 별도 사례는 기존에도 EXCERPTS였으나 사유는 malformed였다.

표준 HTTP 파서에서 길이 제한을 둔 read는 응답을 모두 받지 못해도 짧은 바이트열을 돌려줄 수 있다. 이제 읽기 전의 예상 길이를 저장하고 원래 크기 제한을 유지한 채 받은 길이를 비교한다. 청크 종료가 누락되어 IncompleteRead가 발생해도 같은 사유로 보류한다. 생성 전 목록 오류는 생성 요청 0건, 생성 중 또는 생성 후 오류는 1건이다.

## 새 프로세스에서 확인한 동작

운영체제별로 압축을 풀고 127.0.0.1의 임시 포트에서 합성 응답을 제공했다. 시험용 연결 코드만 기본 11434 포트를 시험 포트로 바꾼다. 모델 서버 외부의 상태나 실제 모델 품질은 측정하지 않았다.

|조건|프로세스 수|결과|
|---|---:|---|
|모델 없는 기준 조회|1|한국어 수첩 2행과 확인값|
|목록 전후와 생성에서 길이 미달, JSON 중단, 청크 중단|5|EXCERPTS, 원문과 위치 유지, 답변과 인용 번호 없음|
|중단 직후 입력 확인값으로 재조회|5|기준과 일치, 서버 요청 0건|
|자료 없는 생성 중단|1|HOLD, 종료 코드 3|
|정상 길이 지정, 연결 종료 방식, 청크 전송|3|MODEL_DRAFT, 내선 321, 출처 1|

길이를 선언하지 않고 연결 종료로 본문을 구분하는 방식에서는 정상 종료와 중단을 길이만으로 구별할 수 없다. 이 시험은 길이 또는 청크 구조로 확인 가능한 중단을 다룬다.

    python -I -m unittest discover -s tests -p "test_interrupted*.py" -v
