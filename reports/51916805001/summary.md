# S12·S13·S19·S20 · AXNODE 한글 섹터 목차와 본문 해시 대조

2026-12-26 16:47 KST · [사전 기준](../../docs/offline/envelope-v1.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-3fd86dc.zip)

[기존 검사](https://github.com/hibi89/AXI/actions/runs/51916281897) fdb2e215086d7bb4ea46f544a9e228b51650f4bd · [소스](https://github.com/hibi89/AXI/actions/runs/51916587575) 3fd86dcb476ab08ddb6e46ae949717ca1e5ac7d0 · [ZIP 검증](https://github.com/hibi89/AXI/actions/runs/51916805001) d8a204de617f6dcd5d5814e292f6d4f9d1858774

windows-2022 359건 통과·1건 생략, ubuntu-24.04 325건 통과·35건 생략. 기존 353개 시험을 유지하고 7개를 추가했다.

|파일 또는 결과|SHA-256|
|---|---|
|ZIP|ff96891652c0db350f2a438f2a1234b0ca067295fb372023b9a601758dd942b5|
|영문|456283530aeeb7e1e54c42845265795f920c089c4d6cc9d533810cb03cbfe704|
|한글|e1bc41724993f59ea60fd9f773c23a1f407017cf1a04ba9084298cd5916becee|
|승인 정산 파일|2fdc99d592ad2c239e2b69e71fb87db91558bc07bd7ebbe76a49ae3488a4bc2e|
|정산 결과|02411707f58f589d11aca4ba77ff518230ee3a8640520e5b218b0fc4c7bd1c1f|

기존 정산 파일은 별도 읽기 코드에서도 두 섹터의 위치와 길이, 해시가 일치했다. 기존 코드와 수정 후 소스, 패키지 커밋의 소스 시험에서 정산 파일과 승인 후 실행 결과의 해시가 각각 같았다. 모델 호출은 0건이었다.

## 호환 범위

[원본 설계 §3 및 §7](https://github.com/hibi89/Freelancer/blob/fa30a28aa61c166b519ddb2663c3620537767f4e/docs/FINAL_BLUEPRINT.md)과 [AXI 계약](../../docs/AXNODE_CONTRACT.md)에 공개된 파일 구조를 시험했다. 시제품의 실행기와 당시 CSV 예제 파일은 이번 비교에 없다. [517바이트 한글 예제](../../docs/offline/examples/hangul.axnode)의 명령 섹터 세 개는 실행 의미가 없는 시험용 바이트다. 이 파일은 원본 시제품의 명령 재현이나 승인된 실행용 패키지가 아니다.

[생성기 및 읽기 시험](../../tests/test_envelope_wire.py)은 AXI pack이나 구조체 상수를 사용하지 않고 정수 폭과 바이트 순서로 파일을 만든다. [고정 시험 자료](../../tests/envelope_vectors.json)에 파일 바이트, 해시, 섹터별 해시와 위치를 기록했다. 영문·한글 예제의 본문과 섹터 ID는 동일하다. 이름은 목차에만 있고, 길이는 UTF-8 바이트 기준이다.

|한글 이름|종류|시작 위치|크기|
|---|---:|---:|---:|
|제어|1|64|27|
|읽기|2|91|8|
|합계|2|99|8|
|보고서|2|107|8|
|자료|3|115|19|

## 결과 해석

이전 37935a3 패키지에서 영문 파일은 두 검사를 모두 통과하고 한글 파일은 거절됐다. 새 패키지에서 두 파일 모두 목차와 본문 해시를 대조했다. [압축본 대조](../../tests/test_wire_archive.py)는 운영체제마다 CLI 프로세스 13개를 소켓과 하위 프로그램 실행이 차단된 상태로 시작했다. Windows 작업대에서도 파일 선택 응답을 대체해 한글 목차를 확인했다.

- 이름은 영문자와 완성형 한글 음절로 시작한다. 뒤에는 ASCII 숫자와 밑줄, 하이픈도 허용한다. 80바이트 이름을 읽고 81바이트, 잘못된 UTF-8, 중복, 분해 자모, 경로와 제어 문자를 거절했다. 이름을 정규화해 다른 바이트로 바꾸지 않는다.
- 본문 첫 바이트만 바꾸면 inspect는 목차만 표시하고 validate가 거절한다. 목차를 바꾸면 두 명령 모두 거절한다.
- 한글 예제의 승인 대조는 HOLD였고 실행도 거절됐다. 새 작업공간을 만들지 않았다. 기존 출력과 실행의 이름 규칙은 유지한다. 검증 성공은 발행자나 실행 권한을 보증하지 않는다.

## 재현

    python -I -m unittest discover -s tests -p test_envelope_wire.py -v
    python -I -m unittest discover -s tests -p test_wire_archive.py -v

[한글 예제](../../docs/offline/examples/hangul.axnode)를 압축을 푼 폴더에 따로 보관했을 때 다음 두 명령을 사용할 수 있다.

    python -I axi.pyz node inspect hangul.axnode
    python -I axi.pyz node validate hangul.axnode
