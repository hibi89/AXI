# R050 · 최종 파일 재현과 다운로드 확인

[실행](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53143606590) · [시험 커밋](https://github.com/hibi89/IL-LABS-VonNeumann/tree/70657a3a631820074f5058bba6039d23c6126595) · [Windows](win32.jsonl) · [Ubuntu](linux.jsonl) · [1.2 인수](../53142479671/summary.md) · [통합 기록](../../docs/speed/ZERO.md)

Windows Server 2022와 Ubuntu 24.04의 GitHub 호스팅 CPU에서 다음 검사를 완료했다. 이 회차에서는 저장해 둔 응답과 입력 생성기로 재현했다. 실모델 추론 결과는 [R049](../53142585441/summary.md)에 있다.

|확인 항목|각 환경의 결과|
|---|---|
|현재 ZIP과 HTML의 고정 다운로드|github.com과 raw.githubusercontent.com에서 인증 없이 네 요청 모두 HTTP 200. 저장소의 파일과 바이트 일치|
|과거 집계기|R009 집계 원상 복구 확인, 문장·가설 교정·새 조합의 집계 대조|
|보관한 4B 결과|R042·R044·R049에서 동결한 Windows·Ubuntu 자료 여섯 묶음을 당시 ZIP 코드로 재생. 선택, 수량, 반례와 성적 일치|
|R045|256종과 8,192개 수량을 다시 생성. [기록](../53141477904/chains.jsonl)과 일치|
|R048|384종과 24,576개 수량을 1.1.1·1.2 실행 파일로 재검사. 동결 지문, 두 환경 요약과 [구성별 기록](../53142720354/controls.jsonl) 일치|
|모델 연결 옵션|임시 루프백 서버의 저장 응답 4건과 프롬프트 대조. 모델 식별값 불일치 또는 입력 불가 시 생성 요청 0건|
|저장 기록과 반례|구버전 세 개에서 만든 검증서 복원 및 변조 거부. 이전에 놓친 다섯 가설 전부 기각|

현재 ZIP 안의 AX-ZERO.pyz SHA-256은 `b1e92d1c5029827a4ebb756fa777ca1defcb8ffa4389d298721d11e42eaa8a16`이다. [모델 인터페이스 검사](../../ci/zero_model_contract.py)는 일회용 호스팅 실행기에서만 작동한다. 실제 Ollama 설치는 검증하지 않았다. [오프라인 재현](../../ci/zero_transfer_replay.py)과 [집계](../../docs/speed/aggregate_transfer.cjs)에는 가중치가 필요 없다.
