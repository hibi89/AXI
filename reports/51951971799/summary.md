# 경험 선택 목록의 읽기 비용 절감

2026-12-26 22:20 KST · [검증 ZIP](../../packaging/AXI-f0234d3.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 31db7584cdb977d318c46920d0251031859fe33f09de08b3f48b7f1b84d41bae. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[f0234d3e4](https://github.com/hibi89/AXI/actions/runs/51951487150/job/160624158766)|windows-2022|500|1|535.195|
|[f0234d3e4](https://github.com/hibi89/AXI/actions/runs/51951487150/job/160624159180)|ubuntu-24.04|427|74|179.001|
|[b5c39871d](https://github.com/hibi89/AXI/actions/runs/51951971799/job/160625671317)|ubuntu-24.04|429|74|184.219|
|[b5c39871d](https://github.com/hibi89/AXI/actions/runs/51951971799/job/160625671748)|windows-2022|502|1|577.806|

[사전 조건](../../docs/REGISTRY_SCALE_V1.md) · [실험 코드](../../ci/registry_scale.py) · [실행](https://github.com/hibi89/AXI/actions/runs/51951982965)

1622c9c1f120c66c2e596643937f0c98f9573db7에서 Python 3.11로 python -I -B ci/registry_scale.py 실행. 기준 AXI-ebd2a12.zip과 비교했다. 최신 상태와 본문을 하나의 SQL로 읽고 선택 목록에 필요한 열만 유지한다. 일치하지 않는 버전도 해시와 ID, 버전, 상태 확인을 거친다.

|환경|버전 수|목록 읽기 SQL 전 → 후|중앙 ms 전 → 후|최고 할당 바이트 전 → 후|
|---|---:|---:|---:|---:|
|compare (ubuntu-24.04)|24|49 → 1|1.109 → 0.987|56421 → 31466|
|compare (ubuntu-24.04)|240|481 → 1|7.054 → 4.230|450591 → 192571|
|compare (ubuntu-24.04)|2400|4801 → 1|194.461 → 36.494|4485916 → 1626355|
|compare (windows-2022)|24|49 → 1|1.558 → 1.523|56486 → 30361|
|compare (windows-2022)|240|481 → 1|5.862 → 3.834|452203 → 187231|
|compare (windows-2022)|2400|4801 → 1|137.507 → 27.355|4486009 → 1624934|

5종 질의의 순서와 반환 해시가 같았다. 원장 읽기 전후에 버전과 이력, 활성 자료가 변하지 않았다. 2400건의 전체 목록 중앙시간과 최고 할당량이 양쪽에서 모두 20% 이상 개선됐다. SQL 수는 레지스트리 접속 후 목록 내부 SELECT와 WITH만 셌다. 시간은 준비 실행을 뺀 5회 중앙값이고 메모리는 별도 tracemalloc 한 번이다. 소규모 Windows에서는 시간 차가 작다. 이 표본은 읽기 시험용 합성 메타데이터다. 실행이 검증된 2400개 경험이나 모델 전체의 속도 개선을 뜻하지 않는다.
