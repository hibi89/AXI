# Windows에서 계산 규칙 가르치기와 기본 자원 점검

[사용법](../../packaging/OFFLINE.md) · [ZIP](../../packaging/AXI-59cc7a2.zip) · [원시 관측값과 커밋](results.json) · [화면 시험 계획](../../docs/offline/lesson-ui-v1.md) · [자원 시험 계획](../../docs/offline/resources-v1.md)

SHA-256 1b914cd3401efb42000ac0fb3c3e113e8f8dcd3cb074498e6611bb15c3c1c7d9

## 재현

패키지 2d916a09ddb45b5fa0c5b88cfdbbdd48f7920b88와 최종 시험 커밋 03191f3227fe18f3dd30f3d0b43388c1ac6ab306에서 Python 3.11로 python -I -m unittest discover -s tests -v 실행. [이전 실행](../51927033111/summary.md)의 391개 검사 이름을 포함한다. 완주한 두 실행기의 동일 단계 번들 해시가 일치했다. 취소된 실행은 합산하지 않았다. 통과 수에서 실패와 생략을 제외했다. 생략 사유는 각 실행 로그에 있다.

|단계|소스 또는 시험 커밋|실행기|통과|실패|생략|초|
|---|---|---|---:|---:|---:|---:|
|[자원 소스](https://github.com/hibi89/AXI/actions/runs/51927941631/job/160550135723)|057e4a264b|ubuntu-24.04|357|0|37|114.806|
|[자원 소스](https://github.com/hibi89/AXI/actions/runs/51927941631/job/160550136033)|057e4a264b|windows-2022|393|0|1|431.656|
|[자원 ZIP](https://github.com/hibi89/AXI/actions/runs/51928232693/job/160551076720)|ece8464e23|ubuntu-24.04|358|0|37|136.464|
|[자원 ZIP](https://github.com/hibi89/AXI/actions/runs/51928232693/job/160551077237)|ece8464e23|windows-2022|393|1|1|368.942|
|[작업대 소스](https://github.com/hibi89/AXI/actions/runs/51928293614/job/160551272638)|85bb56c453|ubuntu-24.04|358|0|38|148.37|
|[작업대 소스](https://github.com/hibi89/AXI/actions/runs/51928293614/job/160551272969)|85bb56c453|windows-2022|394|1|1|258.528|
|[작업대 ZIP](https://github.com/hibi89/AXI/actions/runs/51928631452/job/160552313882)|8ca410549a|windows-2022|395|2|1|367.283|
|[작업대 ZIP](https://github.com/hibi89/AXI/actions/runs/51928631452/job/160552314061)|8ca410549a|ubuntu-24.04|359|0|39|173.02|
|[질문 비교](https://github.com/hibi89/AXI/actions/runs/51928801701/job/160552841070)|d95cfe0fb2|ubuntu-24.04|360|0|39|159.613|
|[질문 비교](https://github.com/hibi89/AXI/actions/runs/51928801701/job/160552841425)|d95cfe0fb2|windows|취소|—|—|—|
|[진단 수정](https://github.com/hibi89/AXI/actions/runs/51928895386/job/160553137443)|42ddbe38c6|windows-2022|397|2|1|428.195|
|[진단 수정](https://github.com/hibi89/AXI/actions/runs/51928895386/job/160553137697)|42ddbe38c6|ubuntu-24.04|361|0|39|179.045|
|[수정 ZIP](https://github.com/hibi89/AXI/actions/runs/51929274317/job/160554338597)|67f09924dc|ubuntu-24.04|363|0|40|141.352|
|[수정 ZIP](https://github.com/hibi89/AXI/actions/runs/51929274317/job/160554338862)|67f09924dc|windows|취소|—|—|—|
|[직접 검증](https://github.com/hibi89/AXI/actions/runs/51929329854/job/160554516889)|59cc7a2e89|ubuntu-24.04|365|0|41|122.019|
|[직접 검증](https://github.com/hibi89/AXI/actions/runs/51929329854/job/160554517166)|59cc7a2e89|windows-2022|403|2|1|406.419|
|[확인 ZIP](https://github.com/hibi89/AXI/actions/runs/51929606241/job/160555387134)|2d916a09dd|ubuntu-24.04|366|0|42|122.109|
|[확인 ZIP](https://github.com/hibi89/AXI/actions/runs/51929606241/job/160555387383)|2d916a09dd|windows-2022|405|2|1|443.499|
|[복원·구판 대조](https://github.com/hibi89/AXI/actions/runs/51929794160/job/160555975766)|03191f3227|ubuntu-24.04|367|0|42|156.345|
|[복원·구판 대조](https://github.com/hibi89/AXI/actions/runs/51929794160/job/160555975968)|03191f3227|windows-2022|408|0|1|339.922|

51928801701에서 Windows 작업이 8분에 중단됐다. 계산식 12종 검사가 끝나고 test_workflow_v1 도중 취소됐다. 마지막 실행에서는 공개 저장소의 표준 Windows 실행기 제한을 14분으로 조정했다. Ubuntu 제한은 8분이다. 취소 행은 세부 시험 통과 수를 보고하지 않는다.

## Windows 진단의 차단과 수정

057e4a2와 85bb56c ZIP의 기본 doctor를 새 프로세스에서 실행했을 때 소켓 관련 이벤트와 외부 프로그램을 금지한 감사 훅이 종료 코드 98로 중단시켰다. 구판의 첫 차단 이벤트는 socket.gethostname이었다. 이는 로컬 호스트 이름 조회이며 외부로 통신했다는 증거는 없다. 운영체제 이름은 이제 sys.platform에서 직접 가져온다.

[구판 재현](../../tests/test_resource_archive.py)에서는 차단된 이벤트가 정확히 일치하는지 확인한 뒤 구판에만 가상 이름을 주입하자 subprocess.Popen도 차단됐다. 이 두 번째 차단으로 첫 수정 후에도 구판 검사가 실패했다. 최종 검사에서는 구판 두 개의 platform.system 값을 Windows로 고정해 나머지 출력도 대조했다. 수정 소스와 [수정 ZIP](../../tests/test_strict_bundle.py), [최종 ZIP](../../tests/test_checked_bundle.py)은 이름 대체 없이 기존 차단 조건 그대로 통과했다. 실행 뒤 .axi 디렉터리가 생성되지 않았다.

## 합성 장바구니

이 절의 실행 대상은 최종 소스와 85bb56c 및 42ddbe3 ZIP이다. 59cc7a2 ZIP은 아래 별도 정답·복원 시험에 사용했다.

[실행 코드](../../tests/lesson_probe.py)에서 가격 목록·할인액·정답 세 쌍을 입력하고 추가 질문에 답했다. 훈련 정답은 130, 16, 4, 0이다. 할인액 2와 가격 1에서 0을 선택해 음수 결과를 허용하는 뺄셈과 구분했다. 중복과 비정상 입력, 수정 뒤 저장 금지, 마지막 행 취소, 기본 거절, 승인 전 명세 변경을 검사했다. 거절과 변경 뒤 실행 및 경험 수는 0이다.

Windows Tk 8.6.12에서 소스와 ZIP의 실제 위젯을 호출했다. 파일 선택과 대화상자 응답은 자동화했다. 760×570 창에서 주요 위젯 경계를 확인했다. 별도 cart-validation.json으로 검증하고 승격한 뒤 내보낸 AXNODE를 실행했다. [2,8]에서 15를 할인하면 0, [12,16,5]에서 6을 할인하면 27이었다. 두 실행의 모델 호출은 0이었다. 같은 사례를 두 번 재현했다. 32개 예제로 두 번째 초안을 등록해도 첫 버전의 사전 대조가 MATCH였다. 33번째 예제는 거절했다.

## 추가 질문의 효과와 한계

[사전 계획](../../docs/AXZERO_FAMILY_V1.md)과 [실행 코드](../../tests/test_rule_family.py). 85bb56c와 42ddbe3 ZIP에서 반복했다. 아래 표는 42ddbe3 기준이다. 처음 세 예제는 1만 나열해 합과 길이가 같았다. 같은 형태를 세 건 더 준 대조군은 12개 모두 보류했다. 후보 간 답이 다를 입력을 선택하면 한 번의 질문으로 10개, 두 번으로 2개를 구분했다.

|후보 식|대조군 잔여 후보|추가 답 수|검증|새 입력|
|---|---:|---:|---:|---:|
|sum(prices)|2|1|4|4|
|sum(prices)+discount|2|1|4|4|
|sum(prices)-discount|4|2|4|4|
|max(0,sum(prices)-discount)|4|2|4|4|
|sum(prices)*discount|2|1|4|4|
|min(sum(prices),discount)|2|1|4|4|
|len(prices)|2|1|4|4|
|len(prices)+discount|2|1|4|4|
|len(prices)-discount|4|1|4|4|
|max(0,len(prices)-discount)|4|1|4|4|
|len(prices)*discount|2|1|4|4|
|min(len(prices),discount)|2|1|4|4|

각 실행기에서 12종 × 새 입력 4개를 자동 경로와 AXNODE로 각각 실행해 독립 산술 정답과 대조하고 두 출력의 해시 일치를 확인했다. 모두 같은 문법에서 파생한 공개 사례다. 훈련·검증·새 입력 쌍의 SHA-256과 질문은 results.json의 families에 기록했다. 합계 100을 상한으로 둔 별도 반례는 작은 훈련값만 보면 단순 합으로 잘못 확정될 수 있었다. [80,60]의 정답 100을 검증에 넣자 격리됐고 승격 및 내보내기가 거절됐다.

## 별도 정답 입력과 복원

[직접 확인 계획](../../docs/offline/lesson-checks-v1.md) · [복원 계획](../../docs/offline/lesson-restore-v1.md) · [복원 검사](../../tests/test_lesson_move.py)

[기능 시험](../../tests/test_lesson_checks.py)은 훈련 32건에서 빈 목록의 앞 29개 후보를 사용한 뒤 할인액 36을 새로 선택했다. 확인 입력을 고르는 동안 후보 식을 실행하면 실패하도록 했다. 한 값만 반복한 답, 불리언, 정수 범위 초과, 바뀐 질문, 같은 이름의 다른 자료, 초안 철회를 거부했다.

[Windows 자동 시험](../../tests/lesson_probe.py)은 가격 목록과 할인액으로부터 정답을 입력했다. 대화상자와 파일 선택은 자동 응답이다. 확인 취소와 답 편집 및 승인 직전 철회에서 확인 파일을 만들지 않았다. 소스와 ZIP에서 저장한 두 JSON의 해시가 일치했다.

|가격 목록|할인|첫 검증|별도 초안|
|---|---:|---:|---:|
|[]|7|0|0|
|[0, 4]|0|4|4|
|[1, 0, 2]|8|0|0|
|[81, 39]|5|115|100|

첫 검증은 통과 후 승격을 기다렸다. 다른 초안은 마지막 정답 불일치로 격리되고 승격 버튼이 비활성화됐다. 사용자가 잘못 입력해도 격리될 수 있다. 네 입력은 공개된 합성 자료다. 사용자가 규칙을 미리 볼 수 있어 독립 블라인드 평가로 볼 수 없다. 물리 장치와 모델 품질은 미확인이다.


새 ZIP에서 최초 네 쌍을 담은 파일의 SHA-256은 2bba83dd38012023946760ea3a32b6773db904707d774f7c2d99f3ec57fc737d이다. 별도 폴더로 복사해 복원한 자료와 두 실행기에서 일치했다. 확인 자료만 바꾼 사본은 거절하고 목적지에 .axi를 만들지 않았다. 정상 사본에서 최초 자료 순서를 바꾸거나 훈련 자료를 재사용하면 거절했다. 새 자료 세 건은 모두 통과했고 다시 다른 세 건 중 마지막에 반례를 주자 2건만 맞아 격리됐다. 원본의 AXNODE는 MATCH, 복원본은 HOLD였다. 오프라인 사본 사이에 철회가 자동 전파되지 않는다는 점에 유의한다.

## ZIP의 doctor 결과

[자원 검사](../../tests/test_host_resources.py)와 [새 ZIP 검사](../../tests/test_checked_bundle.py)에서 전체 용량과 가용량의 범위를 대조했다. 값은 바이트 단위이고 실행 중 가용량은 변한다. results.json의 latest는 최종 수정 패키지에서 관측한 값이다.

|실행기|RAM 전체|RAM 가용|디스크 전체|디스크 가용|VRAM|
|---|---:|---:|---:|---:|---|
|ubuntu-24.04|16760315904|15812206592|154894188544|91057192960|UNMEASURED|
|windows-2022|17174360064|14541123584|274284392448|82259685376|UNMEASURED|

Windows 화면에서 첫 관측 뒤 RAM 접근 실패를 주입하자 기존 값은 미측정으로 바뀌었고 디스크 가용량은 0에서 2 GiB로 갱신됐다. 실제 표의 값은 GitHub 호스트에서 관측한 것이다. 물리 USB·재부팅·GTX 1050 Ti·모델 추론·독립 시각 검수는 이 시험으로 판정할 수 없다.
