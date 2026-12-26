# S05·S19·S20 · 단절 대비 통합 점검

2026-12-26 14:38 KST · [Actions](https://github.com/hibi89/AXI/actions/runs/51903438361) · [측정값](samples.json) · [고정 절차](https://github.com/hibi89/AXI/blob/7a87a1c67d71dff1a8252b56592fe1ac1c1b9a74/docs/offline/kit-v1.md)

- 소스 1c5f2cf734ded83b45212923b8c7f7a4bb9fb1d5
- ZIP 및 시험 6fd543ded554a3ba525e426ce3d3dc33a0ec7a5a
- SHA-256 2aeae9fa41a13845974bcf67fb289972e8770ea513b30ae165567648e7b71f7a
- ubuntu-24.04 268건 통과·29건 생략, windows-2022 297건 통과

## ZIP에서 실행한 조건

|조건|판정|요청|일반과 문서 /2|대화 /4|대조|사유|
|---|---|---:|---:|---:|---|---|
|basic|BASIC_ONLY|0|0|0|NOT_RUN||
|ok|PROBES_PASS|7|2|4|PASS||
|absent|HOLD|0|0|0|NOT_RUN|unavailable|
|wrong|HOLD|7|1|4|PASS|answer_or_source_mismatch|
|switch|HOLD|2|2|0|NOT_RUN|model_pin_mismatch|
|drop|HOLD|5|2|1|PASS|unavailable|
|blind|HOLD|7|2|4|MISS|control_inconclusive|

미실행 문답은 정답 수에 포함하지 않았다. basic은 모델을 지정하지 않은 실행이고 absent는 지정한 서버가 연결을 거절한 조건이다. wrong은 문서 답변은 맞고 출처가 틀렸다. switch에서는 생성 두 번이 끝난 뒤 모델 확인값이 달라졌다. drop에서는 다섯 번째 생성 요청 중 연결이 끊겼다. blind에서는 문맥 없이도 지정한 이름을 추측했다.

## 재현 범위

Python 3.11에서 `python -I -m unittest discover -s tests -p "test_offline_kit*.py" -v`로 재현한다. [소스 시험](../../tests/test_offline_kit.py)은 기본 작업 실패, 임시 폴더 오류, SQLite 오류, 취소와 불완전한 응답을 포함한다. Windows에서는 실제 대화 창에서 작성 중인 질문을 보존하며 점검하는지 확인했다. [ZIP 시험](../../tests/test_offline_kit_bundle.py)은 해시 확인과 압축 해제 후 조건마다 독립 프로세스로 실행했다. 소켓 이벤트를 차단하고 모델을 지정한 경우에만 모의 HTTP 응답을 사용했다. 모델 미지정 시에는 모의 서버 없이 기본 작업 다섯 건을 검사했다.

실제 모델 성적은 NOT_RUN이다. 운영체제의 외부망 차단, USB 이동과 실기기 성능은 이 시험의 범위에 포함되지 않는다.
