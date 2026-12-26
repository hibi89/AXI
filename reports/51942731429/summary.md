# 선택한 경험과 작업 명세 대조

2026-12-26 20:51 KST · [검증 ZIP](../../packaging/AXI-0ec1800.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 db2c146f2e9ad2487a2efe4a4cb5757ffe39ea2328b2a7f34db386e5a45a0a79. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[0ec180091](https://github.com/hibi89/AXI/actions/runs/51942414504/job/160595742229)|ubuntu-24.04|399|59|124.431|
|[0ec180091](https://github.com/hibi89/AXI/actions/runs/51942414504/job/160595742517)|windows-2022|457|1|458.886|
|[3dc8aec0b](https://github.com/hibi89/AXI/actions/runs/51942731429/job/160596743831)|windows-2022|460|1|472.929|
|[3dc8aec0b](https://github.com/hibi89/AXI/actions/runs/51942731429/job/160596744284)|ubuntu-24.04|401|60|121.831|

[대조 범위](../../docs/SPEC_ASSESSMENT.md) · [검사](../../tests/test_spec_assessment.py)

- 초안과 검증 대기, 선택 해시 변경, 잘못된 명세, 쓰기 권한 누락, 환경과 출력 변경, 음수 예제, 필드명·업무 변경과 승인 철회를 거절했다.
- 승인한 계산식은 결과 확인 전 L2, 확인한 동일 입력은 L0, 결과 승인 철회 후 다시 L2로 예측했다. 확인 전과 직후 실제 계산 경로를 대조했다. 정산 예상 경로는 L1이며 자료 철회 후 보류했다.
- 대조 중 계산식이나 모델을 호출하면 실패하도록 설정했다. 전후 작업·변경·영수증·활성·버전 테이블 내용이 같았다. Windows에서 명세 선택 도중 대상 버전을 바꾼 경우 보류했다. ZIP 명령행은 철회 버전의 종료 코드 3과 not_active를 확인했다.

명세 대조는 해당 시점의 조건 확인이다. 결괏값의 정확성, 환경의 실제 실행 가능성이나 이후의 승인을 보장하지 않는다. 실제 실행은 별도 검사를 거친다.
