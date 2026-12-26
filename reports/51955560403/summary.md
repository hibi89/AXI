# 사전 대조와 실제 재사용의 범위 일치

2026-12-26 22:49 KST · [검증 ZIP](../../packaging/AXI-c2ad53a.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[c2ad53abd](https://github.com/hibi89/AXI/actions/runs/51955125195/job/160635604761)|ubuntu-24.04|435|77|139.403|
|[c2ad53abd](https://github.com/hibi89/AXI/actions/runs/51955125195/job/160635605038)|windows-2022|511|1|684.801|
|[9a7c9d20c](https://github.com/hibi89/AXI/actions/runs/51955560403/job/160636979866)|windows-2022|513|1|527.93|
|[9a7c9d20c](https://github.com/hibi89/AXI/actions/runs/51955560403/job/160636980365)|ubuntu-24.04|437|77|168.332|

[실험 설계](../../docs/EXECUTION_SCOPE_V1.md) · [초기 중단](https://github.com/hibi89/AXI/actions/runs/51954356640) · [기준선](https://github.com/hibi89/AXI/actions/runs/51954565150) · [회귀 검사](../../tests/test_execution_scope.py)

각 OS에서 같은 조건 3건과 다른 조건 6건을 비교했다. 첫 측정기는 명시적 거부 예외에서 멈췄다. 원장에 남은 보류를 읽도록 수정해 AXI-6ada893.zip으로 다시 측정했다. 계산식 출력 경로 변경 2건, 정산 출력 경로와 환경 변경 각 1건에서 사전 보류에도 결과가 생겼다. 허용된 작업 폴더 안에서 관찰한 불일치다.

새 소스와 ZIP은 원본 명세의 영수증과 해시를 확인하고 출력 명세와 환경을 재검사한다. [첫 수정](https://github.com/hibi89/AXI/actions/runs/51954675931)은 정산 재계산도 막아 기존 test_change_impact에서 실패했다. 정산의 환경 변경은 계획을 유지하고 사전 대조와 UI에 환경 변경을 표시하도록 고쳤다. 기존 승인과 식별자를 바꾸지 않았다. 각 OS의 두 실행 형태 모두 같은 조건 3건과 정산 환경 변경 1건은 완료, 변경 5건은 보류, 판정 불일치 0건이다. 첫 정산 환경 변경에서 이전 단계 사용은 0건이었다. 동일 조건의 계산식 자동 실행은 L2, 파일 지정은 AXNODE다. 자동 정산은 별개 경로라 제외했다. 계산식 환경 변경은 승인 식별자가 달라져 보류 이유 문자는 다를 수 있다. 모델 없는 합성 작업이며 의미상 정확도를 보장하지 않는다.
