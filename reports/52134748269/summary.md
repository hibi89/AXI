# BASE04 · APP03 지정 파일의 세 가지 판정

[최종 시험](https://github.com/hibi89/AXI/actions/runs/52134748269) · [원시 행](results.json) · [경로와 계획 형식](../../docs/APP03_PREVIEW.md) · [시험 코드](../../ci/contract_gate.py) · [회귀 검사](../../tests/test_package_decision.py)

후보 소스 5f500501874591bd0e99d529da784ea12eb1177b. Python 3.11에서 `python -I -B ci/contract_gate.py` 실행. Windows Server 2022와 Ubuntu 24.04의 임시 빌드 SHA-256은 `ce9079ba30ce5ef886ffa0aaf61e3aab11b836b7853cdbeeeeb1a71cd686b6f5`로 일치했다. 기존 AXI-c2ad53a.zip은 변경하지 않았다.

|시험|결과와 근거|
|---|---|
|정상 파일|완료, 합계 150·2건과 결과 파일 해시 일치|
|반대 정산 키 양방향|기존 FAILED / ValueError에서 HOLD / settlement_identity_mismatch로 변경. PRECHECK 후 종료, 실행 폴더·산출물·그래프 호출 0건|
|잘린 봉투·변조한 목차|FAILED / invalid_envelope. 반대 키여도 손상을 먼저 판정|
|빈 메타데이터·다른 파일의 메타데이터|FAILED / invalid_metadata 또는 envelope_mismatch. 결과 없음|
|금액 충돌|실행 후 HOLD. 상태와 null 합계·null 건수를 담은 결과 객체와 해시 확인|
|예상 밖 계산 오류|실행기에서 주입한 일반 ValueError는 FAILED 유지|

[기준 시험](https://github.com/hibi89/AXI/actions/runs/52133950246)과 새 소스에서 정상 명세 왕복, 미지 필드·중복 ID·가중치·경로 오류, 쓰기 미승인, 작업 해시 변경과 영수증 변조 차단을 검사했다. 두 OS에서 계산식과 정산의 환경·출력 대조 9건이 통과했다. 환경을 바꾼 첫 정산에서 이전 단계 재사용 0건을 확인했다.

최종 임시 ZIP에서도 지정 파일 판정과 공개 입력을 재검사했다. 각 OS에서 L1과 AXNODE가 24쌍 전부 일치했다. 준비 작업은 제외했다. 48개 비교 행이 [기존 ZIP 시험](../52133118367/summary.md)과 동일했다. 반대 키의 추가 거절 2건은 별도 집계했다. 두 OS가 같은 비교 행은 한 벌만 저장했다.

## 직렬화와 한계

공개 명세 24건에 대해 UTF-8, 키 정렬, 기본 ASCII 이스케이프, 말미 개행 없음으로 해시를 두 개씩 남겼다. AXI 원장 값은 Python json.dumps의 separators=(',', ':')인 compact 입력과 일치한다. 다른 열은 같은 명세를 기본 구분자(', ', ': ')로 직렬화한 참고값이다. SMAX 시험판이나 기록을 바꾸거나 별도 성적으로 합산하지 않았다. [체크아웃 줄바꿈](../52133390698/summary.md)은 파일 바이트 비교의 별도 문제다.

새 오류 사유는 신규 지정 파일 실행을 기준으로 한다. 읽기 전용 preflight의 판정, 재개 잠금과 기존 승인 재검사는 분리돼 있다. 일반 읽기 오류·존재하지 않는 파일까지 손상으로 판정하지 않는다. CLI와 원장은 사유를 구분하지만 작업대 오류 표시와 공통 미리보기 연결은 남아 있다. 실제 모델·GPU·SMAX·배포는 시험 범위에서 제외했다.

## 실패와 재시험

- [최초 명세 시험](https://github.com/hibi89/AXI/actions/runs/52133891507)은 영수증 갱신 자체를 거절하는 SQLite 규칙을 예상하지 못했다. 보호 장치를 유지하고 해당 거절과 명세 무결성 실패를 분리했다.
- [비교 시험](https://github.com/hibi89/AXI/actions/runs/52134229353)은 파일을 쓰지 않는 L1에도 반대 파일 거절을 요구했다. [재시험](https://github.com/hibi89/AXI/actions/runs/52134320464)은 L1에서 0건, AXNODE에서 2건을 요구했다.
- [첫 전체 회귀](https://github.com/hibi89/AXI/actions/runs/52134111929)에서 교체된 버전의 예외 호환과 원장 없는 잘못된 파일의 부수 효과 문제가 드러났다. 기존 ValueError 호환을 유지하면서 version_replaced로 구분하고, 기존 원장 없는 손상 파일에서는 새 원장을 만들지 않도록 고쳤다. 기존 회귀 시험은 그대로 유지했다.

## 최종 전체 검사

[52134748270](https://github.com/hibi89/AXI/actions/runs/52134748270)에서 기존 514개 시험 이름을 유지하고 지정 파일 판정 1개를 추가했다. Windows 514건 통과·1건 생략, Ubuntu 438건 통과·77건 생략이다. [작업 번호와 생략 사유](regression.json)를 보존했다. 기존 버전 고정 시험도 포함된 수치다. 새 후보 ZIP만의 별도 검사는 위 52134748269에서 확인한다.
