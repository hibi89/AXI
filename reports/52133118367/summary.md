# BASE01 · APP01~02 공개 입고 정산

[실행 52133118367](https://github.com/hibi89/AXI/actions/runs/52133118367) · 소스 4b7ebd31b45ad149f38d96d6b921eaecbfa51647 · [시험 코드](../../ci/public_mission.py) · Python 3.11에서 `python -I -B ci/public_mission.py`

## 버전별 증거

[10905d3 → 2db2e91](https://github.com/hibi89/AXI/compare/10905d3...2db2e91)은 문서 17개다. [c2ad53a → 9a7c9d2](https://github.com/hibi89/AXI/compare/c2ad53a...9a7c9d2)는 ZIP과 시험 파일 2개다. [기존 보고](../51955560403/results.json)에서 고정한 AXI-c2ad53a.zip의 SHA-256 `8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25`를 각 OS에서 추출 전에 대조했다.

|기존 검사|Windows 2022 통과 / 생략|Ubuntu 24.04 통과 / 생략|양쪽 모두 생략|
|---|---|---|---|
|[소스](https://github.com/hibi89/AXI/actions/runs/51955125195)|511 / 1|435 / 77|0|
|[ZIP 포함](https://github.com/hibi89/AXI/actions/runs/51955560403)|513 / 1|437 / 77|0|

[이름·생략 사유](coverage.json)는 기존 4개 작업 로그를 읽어 비교했다. 공통 512개에 지정 ZIP 검사 2개가 추가됐다. 각 실행에서 두 OS의 시험 이름이 일치했다. 한 OS의 성공이 다른 OS의 생략을 대신하지 않는다.

[참조 목록](inventory.json)은 시험 커밋에서 tests·ci의 Python 파일 216개를 정적 조사한 결과다. ZIP 이름 직접 참조 128개, 빌드 표현 7개로 중복이 가능하다. 직접 이름, 64자리 값, 빌드·압축 표현을 별도로 보존했다. 64자리 값 전부가 ZIP 해시는 아니다. 동적 조합과 간접 참조는 실행 전 확인이 필요하다. 실행 범위와 후보 진단 검사는 c2ad53a, 과거 사전 대조는 0ec1800, [60분 복구](../51951347549/endurance.md)는 ebd2a12다. 전체 회귀를 최신 ZIP만의 결과로 간주하지 않는다.

## 새 ZIP 대조 결과

[공개 입력](../../docs/settlement_cases.v1.json) 8개를 원형·역순·첫 행 반복으로 변환했다. 채점기는 키별 금액 집합으로 정상 18건과 충돌 6건을 검산했다. 별도 작업자에게 명세만 전달하고 ZIP 안의 axi.pyz를 불렀다. 작업자에서 모델 생성·소켓·추가 프로세스 시도를 차단했다. 운영체제 격리 증거는 별도다.

|환경|L1|AXNODE|입력·출력 해시 일치|반대 키 파일|
|---|---:|---:|---:|---|
|Windows Server 2022|24/24|24/24|24쌍|2건 거부|
|Ubuntu 24.04|24/24|24/24|24쌍|2건 거부|

[실제 행과 준비 비용](results.json)에서 두 OS의 48행이 같아 한 벌을 보존했다. D01과 D07은 입력이 다르고 결과는 같았다. D08은 0센트를 포함해 3건이다. D04·06의 업무상 HOLD에는 결과 객체가 있다. 반대 키 파일은 새 출력 없이 FAILED / ValueError로 끝났다. 거절 자체는 확인했으나 명확한 사전 거절 사유와 단계별 미실행 증명은 APP03에서 보강한다. 별도 SMAX 소스판·실모델·GPU 점수는 포함하지 않는다.
