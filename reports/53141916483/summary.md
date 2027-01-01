# R046 · 1.1.1 다운로드와 이전 모델 응답 재생

[Windows](win32.jsonl) · [Ubuntu](linux.jsonl) · [Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53141916483) · [당시 소스](https://github.com/hibi89/IL-LABS-VonNeumann/tree/b61c9e8481d773961907a9feb02a556744573973) · [CLI 시험](../../ci/zero_model_contract.py)

- 1.1.1 ZIP과 HTML을 각 운영체제에서 GitHub 공개 주소 두 곳으로 요청했다. 네 요청 모두 HTTP 200이었고 내려받은 내용이 소스에 보관한 파일과 일치했다.
- R042와 R044 각각 Windows·Ubuntu의 동결 응답을 해당 ZIP에서 다시 평가했다. R045의 256개 입력 구성과 수량 8,192건도 재생했다.
- 격리한 호스팅 실행기의 루프백에서 CLI가 보내는 네 요청을 확인했다. R044의 수식 세 개와 R035B의 숫자 한 개를 기록한 그대로 응답했다. 프롬프트 지문 네 개가 모두 일치했다. 수량 5에서 1번과 3번 식이 잘못 낸 5를 2로 바로잡았다. 해석 불가 입력과 모델 지문 불일치에는 생성 요청이 없었다.
- 이 검사는 저장한 실제 응답으로 인터페이스만 확인한다. Ollama 실설치와 새 모델 추론은 여기서 시험하지 않았다. 공개 파일 확인용 스크립트는 이후 1.2 링크로 갱신했다.
