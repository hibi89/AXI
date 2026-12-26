# 오프라인 표 조회와 충돌 보류

2026-12-26 20:59 KST · [검증 ZIP](../../packaging/AXI-9814b37.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 17e57420a6b9f26361b6165175fe0035a40aa677582e94d5b9cc56e439772f87. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[9814b3713](https://github.com/hibi89/AXI/actions/runs/51943286300/job/160598517350)|ubuntu-24.04|402|61|162.605|
|[9814b3713](https://github.com/hibi89/AXI/actions/runs/51943286300/job/160598517590)|windows-2022|462|1|356.4|
|[1c2098ad0](https://github.com/hibi89/AXI/actions/runs/51943696686/job/160599799993)|windows-2022|465|1|432.801|
|[1c2098ad0](https://github.com/hibi89/AXI/actions/runs/51943696686/job/160599800478)|ubuntu-24.04|404|62|134.743|

[검사 코드](../../tests/test_local_table.py) · [입력 규칙](../../packaging/OFFLINE.md)

- 한글 파일명과 BOM, 인용된 쉼표, 앞자리 0, 두 조건을 대조했다. 모델 ID를 넣어도 답 3과 4행 원문을 반환했다. 소켓 이벤트가 발생하면 실패하도록 했다.
- 순서가 다른 열을 가진 CSV와 TSV에서 13행의 동일 값은 허용했다. 뒤에 다른 값이 추가된 19행은 보류했다. 원문은 다른 값 5종까지만 표시했다. 잘못된 열, 빈 값, 형식 오류, 혼합 문서, 변경된 질문과 형식도 검사했다.
- Windows 창에서 조회와 재확인을 실행했다. ZIP 명령행에서 성공 0과 보류 3을 구분했다. 같은 바이트의 파일명 변경은 허용하고 표 종류 변경을 감지했다.

합성 자료로 정해진 문법의 일치 여부를 검사했다. 자유 문장 이해, 실제 비상 자료의 정확성, 물리적 망 분리와 실사용 장치 성능은 측정하지 않았다.
