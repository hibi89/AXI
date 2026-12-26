# 짧은 대화 요청과 전송 범위 확인

2026-12-26 22:07 KST · [검증 ZIP](../../packaging/AXI-2a03b84.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 ddc3b06c7c11ed82ed97d330251916e76271b69cfcb8712b426dbb861a80010a. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[2a03b843d](https://github.com/hibi89/AXI/actions/runs/51950431883/job/160620888199)|windows-2022|496|1|415.626|
|[2a03b843d](https://github.com/hibi89/AXI/actions/runs/51950431883/job/160620888450)|ubuntu-24.04|424|73|131.275|
|[798675a03](https://github.com/hibi89/AXI/actions/runs/51950987890/job/160622634360)|windows-2022|499|1|535.883|
|[798675a03](https://github.com/hibi89/AXI/actions/runs/51950987890/job/160622634757)|ubuntu-24.04|426|74|188.412|

[사전 조건](../../docs/SHORT_CONTEXT_V1.md) · [검사 코드](../../tests/test_chat_budget.py)

HTTP 전송을 합성 응답으로 대체하고 같은 12개 질문에 같은 길이의 응답을 제공했다. 한국어, 영어와 이모지 질문을 섞었다. 소스와 ZIP, 양쪽 OS의 각 요청 설정, 바이트 수와 제외한 문답 수가 같았다. 대화 원문은 결과에 넣지 않았다.

|설정|12번의 prompt 합계|마지막 요청의 과거 문답|서버에 요청한 num_ctx|
|---|---:|---:|---|
|기본|46528바이트|8쌍|기본 설정|
|짧은 문맥|12852바이트|1쌍|2048|

현재 질문만으로 짧은 입력 한도를 넘으면 전송 전에 막았다. 응답 길이 제한, 보고된 사용량 초과와 모델 변경을 보류했다. Windows에서 거부와 확인 중 변경, 응답 후 초기화와 설정 잠금을 검사했다. CLI에선 초과 질문 보류와 초기화를 확인했다.

전송량을 줄인 대가는 오래된 문답 누락이다. 이 수치는 UTF-8로 인코딩한 prompt 바이트다. JSON 요청 전체, 실제 토큰, 서버의 설정 준수, GPU 점유, 응답 속도와 품질은 측정하지 않았다.
