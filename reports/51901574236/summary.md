# S05·S19·S20 · 독립된 한국어 대화 두 건과 문맥 없는 대조 질문

2026-12-26 14:19 KST · [Actions](https://github.com/hibi89/AXI/actions/runs/51901574236) · [측정값](samples.json)

- 소스 ecf9f31324e1f427126a72087a46f3f2bfa8517b
- ZIP 및 시험 a2b7004a3875117f8b5c611ded80cca3b56f431c
- SHA-256 74ee073480f20c30f2c432ff03bdc0f8eb55b2fe1d2b9de66e6abeabed8aa653
- ubuntu-24.04 259건 통과·27건 생략, windows-2022 286건 통과

[고정 질문과 채점 규칙](https://github.com/hibi89/AXI/blob/ce665a41ca5507772cc66f2987f55b6080db046a/docs/offline/conversation-v2.md) · [패키지 시험](../../tests/test_chat_check_bundle.py) · [첫 검사 실패](https://github.com/hibi89/AXI/actions/runs/51900570169)

## 모델이 없을 때

두 환경의 BASIC_PROBE에서 정산, 충돌 판정, 코드 검토, 문서 검색, 무관한 질문 보류를 모두 통과했다. 모델 호출은 0회다. 운영체제 망 분리 여부는 확인하지 않았다.

## 재현과 판정

Python 3.11에서 `python -I -m unittest discover -s tests -p "test_conversation.py" -v` 및 `python -I -m unittest discover -s tests -p "test_chat_check_bundle.py" -v`로 재현한다. ZIP 내부 파일을 대조하고 각 조건을 새 프로세스에서 실행했다. HTTP 응답을 모의하고 시험 도중 소켓 이벤트가 발생하면 실패 처리했다. 실모델 성적은 NOT_RUN이다.

|모의 조건|일치 /4|요청|미실행|판정|
|---|---:|---:|---:|---|
|문맥에 맞는 두 이름|4|5|0|지정 시험 통과|
|항상 동일한 이름|2|5|0|보류|
|대조에서도 이름을 추측|4|5|0|보류|
|후속 질문 전 모델 변경|1|2|2|보류|
|서버 연결 불가|0|0|5|보류|

대조 1개는 별도다. 대조에서 두 이름 중 하나를 그대로 말하면 이후 4개를 맞혀도 보류한다. 서버가 끊기거나 모델이 바뀌면 나머지 생성 요청을 보내지 않았다. 사전 확인에 실패하면 5개가 모두 미실행이다. 첫 후속 질문 직전 모델 변경 시 해당 행은 보류, 나머지 두 행은 미실행이다. 토큰 사용량이 없을 때 null을 유지했다. Windows 버튼 시험은 별도 점검 후 기존 대화의 두 쌍이 그대로 이어지는지 확인했다.

## 실패와 재검증

최초 시험은 생성 도중 바뀐 모델의 응답도 요청 전 확인값 불일치로 분류한다고 가정했다. 실제로는 요청 전 불일치에서 model_pin_mismatch, 응답 검증 중 변경에서 model_changed가 발생했다. 두 경우를 나눠 전자는 0회, 후자는 1회 전송 뒤 결과를 버리는지 다시 검사했다. 구현 코드는 바꾸지 않고 시험의 시점과 기대값을 바로잡았다.

[최초 ZIP 시험](https://github.com/hibi89/AXI/actions/runs/51900933287)에서 노을 뒤의 조사가 사전 확정 문장과 달라 실패했다. 고정 문장 두 개를 정확히 전송하도록 소스를 수정하고 두 세션의 실제 요청 본문 전체에서 질문을 대조했다. AXI-ebb7983.zip은 사용하지 않는다.

## 범위

실제 실행은 설치한 로컬 전용 모델을 지정해 `python -I axi.pyz chat-check --model MODEL_ID`로 한다. 모델의 자유 대화 능력, 일반화나 정답의 의미적 동등성을 판정하지 않는다. 모의 경로의 숫자는 테스트가 정해진 응답을 올바르게 구분했는지를 나타낸다.
