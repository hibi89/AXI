# AXI · Windows 오프라인 연구용 패키지

Python 3.11과 기본 tkinter, PowerShell 5.1을 준비한다. 외부 Python 패키지와 모델은 기본 데모에 필요 없다. 아직 실기기 인수 전이며 합성 데이터만 사용한다. 별도 계정의 신뢰할 수 있는 개인 폴더에서 작업한다. 출처를 확인하고 압축을 풀기 전에 ZIP SHA-256을 해당 소스 CI 기록과 대조한다. 해시 검사는 서명을 대신하지 않는다.

소스 체크아웃에서는 루트에서 `python -I packaging/build.py AXI.zip`으로 만든다. 새 파일에만 저장한다. ZIP을 새 폴더에 풀고 그 폴더에서 실행한다. PowerShell 정책을 변경할 필요가 없는 직접 실행도 지원한다.

```powershell
python -I axi.pyz doctor
python -I axi.pyz ui
```

작업대의 명세 열기에서 fixtures/settlement.json을 골라 계약을 확인한 뒤 실행과 결과를 누른다. 정상 합계는 150이다. CLI 직접 실행은 현재 폴더의 .axi 디렉터리를 쓴다. 보유 모델 호출은 별도 선택이며 기본 동작은 오프라인이다.

## 문서와 질문을 다시 대조하기

문서로 질문하면 작업대에 문서 확인값이 표시된다. 다음 질문 전 이 64자 값을 따로 보관한다. 나중에 같은 질문과 같은 순서로 파일을 선택하고 확인값을 붙여 넣어 근거 재확인을 누른다. 모델을 부르지 않고 원문이나 문서에 적힌 값을 다시 조회한다. 질문하기는 새 조회로 확인값을 갱신한다.

```powershell
python -I axi.pyz ask --text first.txt --text second.txt --question "회의실 1 예약 시간"
python -I axi.pyz ask --text first.txt --text second.txt --question "회의실 1 예약 시간" --recheck INPUT_RECEIPT
```

INPUT_RECEIPT 자리에 첫 결과의 input_receipt를 넣는다. 파일 내용 전체와 순서, 질문이 같으면 rechecked가 true다. 위치나 파일명은 달라도 된다. 줄바꿈과 UTF-8 서명 변경도 내용 변경에 해당한다. 누락, 불일치, 읽기 오류는 보류하고 이전 확인값을 유지한다. 새 결과가 필요하면 의도한 변경인지 먼저 확인하고 --recheck를 빼서 새로 조회한다.

확인값은 입력을 대조하는 용도다. 소유자, 작성자, 이전 답의 진위나 변경 이력을 인증하지 않는다. 짧은 질문과 자료는 추측할 수 있으므로 확인값도 공개하지 않는다. AXI는 질문과 문서 사본을 원장에 남기지 않는다. 파일과 확인값은 별도로 백업한다.

## 모델 없이 항목별로 찾기

선택한 UTF-8 문서에 한 줄에 한 항목씩 적는다. 예를 들어 아래 두 줄을 수첩에 저장하고 오프라인 질문에서 “회의실 1 예약 시간”을 입력하면 11시와 원문 2행이 표시된다.

```text
회의실 11 예약 시간: 09시
회의실 1 예약 시간: 11시
```

항목명은 최대 160자, 값까지 한 줄에 480자다. 항목명 안의 연속 공백은 하나로 읽고 순서와 대소문자, 단위, 한 자리 번호를 유지한다. 빈 줄과 '# '으로 시작하는 제목은 항목에서 제외한다. 일부 한국어 질문 어미를 줄여 비교한다. 일반 검색과 달리 번호가 빠진 항목이나 일부만 맞는 항목을 정답으로 삼지 않는다. 여러 파일을 선택하면 문서 번호는 선택 목록 순서다.

- LOCAL_VALUE는 한 종류의 값이 발견됐을 때 원문과 첫 출처를 제공한다. 모델을 지정해도 이 경우 생성 요청은 보내지 않는다. 같은 값이 반복되면 한 번만 보여 준다.
- 서로 다른 값이 있으면 HOLD와 conflicting_values를 반환한다. 최대 5종의 값을 발견 순서대로 보여 주고 더 있으면 more_values를 표시한다. 파일의 최신성이나 정확성은 직접 확인해야 한다.
- 항목과 일반 문장이 섞이면 일치 항목은 발췌로만 보여 준다. 이 기능은 일반 문장 속 주장, 유사어, 복잡한 표에서 충돌을 찾아내지 않는다. 일반 문서 검색에는 키워드 방식을 쓴다.

## 단절 대비 점검

작업대 상단에서 오프라인 질문을 열고 단절 대비 점검을 선택한다. 합성 자료로 정산, 충돌 보류, Python 검토, 한국어 검색, 무관한 질문 보류를 시험한다. 열어 둔 문서와 작성 중인 질문은 쓰지 않는다. 임시 폴더를 사용할 수 있어야 한다.

```powershell
python -I axi.pyz offline-check
python -I axi.pyz offline-check --model MODEL_ID
```

첫 명령의 BASIC_ONLY는 기본 작업만 통과했다는 뜻이다. 두 번째는 사용자가 이미 설치한 로컬 Ollama 모델 이름을 지정했을 때만 실행한다. 동일 모델로 한국어 계산과 문서 질문에 각각 한 번 답한다. PROBES_PASS는 두 답과 출처가 지정한 형식으로 일치하고 기본 작업이 통과했다는 뜻이다. 표현이 달라도 보류될 수 있다. HOLD는 종료 코드 3이다. basic이 true라면 기본 작업은 통과했다. 생성 도중 서버가 끊기거나 모델이 바뀌면 중단한다. 모델이 없으면 설치하거나 다운로드하지 않는다. 모델 원문과 질문 기록은 AXI 원장에 남기지 않는다. 서버가 별도로 기록할 수 있다.

외부망 차단 여부나 자유 대화 품질은 점검 결과로 판단할 수 없다. 인터넷 연결이 끊긴 상태에서 다시 켠 뒤 실제 필요한 업무와 복원도 별도로 시험한다.

## 서비스 중단에 대비한 오프라인 질문

인터넷이 끊기기 전에 Python 3.11과 tkinter, 이 ZIP, 필요한 UTF-8 문서와 별도 백업을 준비한다. 이 ZIP에는 모델과 추론 서버가 없다. 생성 답변을 쓰려면 사용 권한이 있는 모델과 로컬 전용 Ollama를 사전에 설치하고 외부망을 끈 채 점검한다. AXI는 모델을 다운로드하지 않는다.

작업대 상단의 오프라인 질문에서 TXT 또는 MD 파일을 선택하고 한국어로 질문한다. 모델 ID를 비워 두면 키워드가 겹치는 원문을 최대 5개까지 파일 이름, 행과 열로 표시한다. 정확한 검색어를 사용하고 문맥과 최신성은 직접 확인한다. 한 글자 단어, 동의어, 긴 줄 경계의 단어는 놓칠 수 있다. 문서 8개, 파일당 512 KiB, 질문 2048자까지 지원한다. 네트워크 공유나 클라우드 동기화 경로 대신 기기에 실제 저장된 문서만 선택한다.

```powershell
python -I axi.pyz ask --text OFFLINE.md --question "재검증 파일"
python -I axi.pyz ask --model MODEL_ID
```

두 번째 명령은 한 줄 질문을 표준 입력으로 받는다. 모델 ID를 지정하면 질문과 일치하는 발췌를 이 PC의 127.0.0.1 포트 11434에 전달한다. 선택한 문서가 없으면 일반 질문도 가능하다. 문서를 지정했는데 일치하는 내용이 없으면 모델을 부르지 않는다. 모델 응답은 검토할 초안이며 인용 번호가 있어도 진위는 보장하지 않는다. 모델 연결에 실패하면 관련 원문을 보여 주고 원문도 없으면 종료 코드 3으로 보류한다. 질문과 답변은 AXI 원장에 저장하지 않는다. 셸 기록과 모델 서버의 별도 기록은 환경에 따라 다르다.

## 사용자 단위 설치 선택

```powershell
.\operate.ps1 Verify
.\operate.ps1 Install
.\operate.ps1 Doctor
.\operate.ps1 Demo
.\operate.ps1 UI
```

기본 경로는 %LOCALAPPDATA%\AXI-Research 이다. 설치 방식에서는 이 경로의 .axi에 기록한다. 종료 후 업데이트 전에 해당 디렉터리 전체를 별도 위치에 복사한다. 새 버전 설치 후 문제가 생기면 이전 설치가 있을 때만 ` .\operate.ps1 Rollback `으로 직전 실행 파일을 선택한다. 스키마가 맞지 않으면 새 빈 경로에 이전 백업 사본을 복원하고 같은 버전으로 확인한다. 활성 패키지에서 ` .\operate.ps1 Uninstall `을 실행하면 활성 프로그램만 제거하고 이전 버전과 연구 데이터는 보존한다. 직접 실행본은 설치 작업이 필요 없다. USB 자동 실행이나 모델 가중치 배포는 지원하지 않는다.

## 백엔드 변환 과제 40개 확인

압축 해제한 폴더를 작업 디렉터리로 사용한다. `python -I axi.pyz bench run --suite backend40 --arm B0 --mode deterministic`은 고정 기준식과 실행기를 점검한다. 40개 과제, 95개 공개 검사, 3회 반복으로 합계 120개 과제 실행과 285개 검사가 생성된다. 실제 모델 호출은 없다. 실행별 .axi/runs 아래 manifest.json, results.jsonl, summary.md를 확인한다.

실제 모델 평가는 별도 모델이 있는 승인된 환경에서만 --mode model과 --model 모델ID를 함께 지정한다. B0은 과제당 1회, B1은 잘못된 형식의 응답을 받거나 호출이 실패하면 최대 2회 호출한다. 공개 검사 정답을 모델 요청에 포함하지 않는다. 공개 결과는 비공개 일반화 점수가 아니다. 모델 실행은 사용자가 설치한 로컬 Ollama에 한정한다.

## 실행 제어와 경험 재사용

작업대에서 실행 중인 행을 선택해 일시정지·계속·취소를 요청한다. CLI에서는 같은 작업 디렉터리의 두 번째 터미널에서 `python -I axi.pyz control pause RUN_ID`처럼 실행한다. resume은 일시정지를 풀고 cancel은 취소한다. 일시정지 요청(PAUSE_REQUESTED)과 중단 확인(SUSPENDED), 취소 요청(CANCEL_REQUESTED)과 취소 완료(CANCELLED)를 구분한다. 진행 중인 모델 호출은 응답이나 시간 제한까지 기다릴 수 있다. 결과 확정을 시작한 EVALUATING 상태에서는 취소를 받지 않는다. 작업 프로세스 자체가 종료됐다면 취소를 다시 요청해 종료를 기록할 수 있다.

### 장바구니 예제

신뢰하는 빈 폴더에서 아래 PowerShell 명령을 순서대로 실행한다. 입력 자료와 계산식은 합성 예제에 한정한다. 실제 모델을 쓰는 경우 --program 대신 --model과 설치된 로컬 모델 이름을 지정한다. 모델이 만든 계산식은 사람의 검토와 별도 검증을 거친 뒤에만 승격한다.

```powershell
$First = python -I axi.pyz task submit --spec fixtures/cart.json | ConvertFrom-Json
python -I axi.pyz run $First.run_id --program fixtures/cart-expression.json
$Draft = python -I axi.pyz experience extract $First.run_id | ConvertFrom-Json
python -I axi.pyz experience verify $Draft.node $Draft.version --checks fixtures/cart-validation.json
```

검증 결과가 validated이고 계산식과 적용 범위를 직접 확인했을 때만 다음을 실행한다. 처음 제출한 입력과 중복되는 검증값을 거부한다. 검증에 실패한 초안은 격리한다.

```powershell
python -I axi.pyz experience promote $Draft.node $Draft.version --reason synthetic-cart
$Package = python -I axi.pyz node export $Draft.node | ConvertFrom-Json
$Next = python -I axi.pyz task submit --spec fixtures/cart.json | ConvertFrom-Json
python -I axi.pyz node run $Package.file $Next.run_id
```

첫 결과는 130이다. prices를 [15,23,65]로, discount를 20으로 바꾼 별도 명세로 새 작업을 접수하면 같은 절차로 83을 계산할 수 있다. node export는 승인 정보까지 옮기지 않는다. 다른 설치에서 승인 기록 없이 파일만 실행할 수 없다.

### 비교 비용

`bench compare --suite backend40 --mode replay`는 사용자가 승격한 개발 과제 중 적합한 항목만 B3~B5에서 사용한다. 재사용 가능한 항목이 없는 경우 NOT_RUN이며 종료 코드 3이다. B0~B5 전체 실제 모델 비교는 --mode model과 --model이 필요하다. 기본 40개 과제와 3회 반복으로 720개 실행이 생성되고 요청당 최대 2회 호출한다. 승인된 로컬 환경에서만 선택한다.

## 격리 진단과 기록 이동

- `python -I axi.pyz diagnose`는 임시 공간에서 합성 정산 150, 후보 검증과 승격, 노드 재사용 3단계, 원장 재열기를 검사한다. 결과는 .axi/diagnostics 아래에 저장한다.
- `python -I axi.pyz diagnose --seconds 28800`은 선택형 8시간 반복 검사다. Ctrl+C로 중단한 뒤 같은 폴더에서 `python -I axi.pyz diagnose --resume ID`로 재개한다. 중단 시간은 제외한다. 여유 공간 128 MiB 미만이면 보류한다.
- 메모리는 현재 프로세스 최고치다. GPU는 지원 장치에서만 장치 전체 순간값을 수집한다. 모델 추론과 목표 장치 합격 여부는 별도 검증 대상이다.
- `python -I axi.pyz export --run ID --redacted`로 기록을 내보낸다. 실제 결과 공유가 가능한 경우에만 --include-result 를 추가한다.
- `python -I axi.pyz inspect-export FILE --spec fixtures/settlement.json`으로 입력과 의존성을 대조한다. 다른 작업은 해당 입력 파일을 지정한다. 검사는 실행 권한이나 승인을 이전하지 않는다.

## 경험별 비용

경험 관리에서 버전을 선택하거나 `python -I axi.pyz experience details settlement.receipt 1`을 실행한다. source는 원본 실행이다. use_totals는 같은 버전과 해시를 사용해 결과를 낸 실행의 합계로 보류 건수는 holds에 표시한다. solve_ns는 계산 함수, attempt_ns는 작업 인수 직후부터 결과 기록 직전까지의 경과 시간으로 일시정지 대기가 포함될 수 있다. 실패와 취소, 승격 준비, 마지막 커밋과 보고서 조회는 합계에서 제외된다. 누락된 시간과 토큰 수는 null이다.

## 분야별 오프라인 실행

`python -I axi.pyz task submit --spec fixtures/qa.python.json`으로 접수하고 반환된 ID로 `python -I axi.pyz run ID`를 실행한다. 결과 해시는 마지막 이벤트의 artifact이며 해당 파일은 .axi/objects 아래에 있다.

- qa.python은 소스를 실행하지 않고 예외 처리와 변경 가능한 기본값의 일부 패턴을 검사한다. 함수 호출의 반환값이나 변수 별칭은 추론하지 않는다.
- research.evidence는 제공된 날짜와 주장을 대조한다. 링크는 열지 않는다. 호스트 대소문자, HTTPS 기본 포트, 문서 내 위치만 다른 주소는 중복으로 거절한다. 예제의 상충한 주장은 HOLD다.
- workflow.events는 주문별 상태와 중복을 검사하며 외부 주문을 변경하지 않는다.
- frontend.table은 JSON의 html 필드에 스크립트 없는 표를 반환한다.

표 작업을 완료한 뒤 작업대의 **표 저장** 또는 `python -I axi.pyz export-table --run ID`를 사용하면 .axi/exports에 UTF-8 HTML 파일을 만든다. 표 내용 전체가 들어가므로 공유 전에 확인한다. 현재 렌더러로 재생성한 결과가 원래 기록과 다르면 저장을 거절한다.

## 로컬 모델 준비 확인

[Ollama 로컬 전용 설정](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)을 확인한다. 서버에 OLLAMA_NO_CLOUD=1을 적용하고 다시 시작한다. 완전한 단절 시험은 외부 네트워크도 차단한 환경에서 진행한다.

`python -I axi.pyz doctor --model ID`는 루프백의 [설치 목록](https://docs.ollama.com/api/tags)에서 지정한 GGUF 항목만 확인한다. 태그 생략 시 latest를 사용한다. 다운로드나 추론은 하지 않는다. 종료 코드 3은 보류이며 목록 확인 성공도 추론 합격을 뜻하지 않는다. 실제 요청 전에도 항목을 확인하며 같은 어댑터의 재시도에서 다이제스트 등이 바뀌면 거절한다. 서버가 제공한 메타데이터에 의존하므로 서버의 외부 통신 차단이나 파일 무결성을 독립적으로 보증하지 않는다.

## 여러 실행에서 모델 고정

`python -I axi.pyz doctor --model ID`가 반환한 model_pin 전체를 보관한다. 다음 실행의 --model 또는 작업대 모델 ID에 이 값을 쓰면 서버의 모델 목록에서 이전과 같은 다이제스트인지 먼저 확인한다. 형식은 `이름:태그@sha256:64자리소문자16진수`다. 값이 다르면 model_pin_mismatch로 생성을 막는다. 서버에는 이름과 태그만 전달한다. 모델 이름만 다시 입력하면 이전 실행의 고정값이 적용되지 않는다. 이 확인은 로컬 서버의 보고를 신뢰하며 가중치 파일을 독립적으로 검사하지 않는다.

## 비교 실험의 모델 확인

Backend40과 정산 비교는 실행 시작 시 지정 모델 정보를 manifest.json에 고정한다. 각 생성 요청 직전과 정상 응답 직후에 같은 정보인지 대조하며 응답의 모델 이름도 확인한다. 생성 길이 제한으로 끝난 답은 JSON으로 읽혀도 채택하지 않는다. 변경되거나 조회가 실패하면 이후 과제를 NOT_RUN으로 남긴다. 직전까지의 실제 호출은 results.jsonl에서 유지한다. model_identity_verified는 한 실험에서 확인한 서버 메타데이터에만 해당한다. 점수의 타당성, 서버가 반환한 내용의 진위, 서로 다른 실행 사이의 동일성을 보증하지 않는다.

## 승인된 변환의 실행 오류

backend.transform 작업에서 모델을 직접 선택한 경우 자동으로 찾은 계산식이 산술·조회·타입 오류를 내면 모델에 한 차례 새 식을 요청할 수 있다. 요구문과 변수 이름, 오류 종류를 사용한다. 입력값과 실패한 식은 따로 보내지 않는다. 명시적으로 고른 .axnode 파일과 수동 식에는 이 동작이 적용되지 않는다. 모델을 선택하지 않으면 오류를 반환한다.

대체 식은 unverified 상태다. 초안을 추출한 후 원래 실패한 입력과 그 정답을 검증 파일에 포함하고, 서로 다른 추가 검증 쌍을 3개 이상 제공한다. 정답을 틀리면 격리한다. 검증 후에도 사용자가 승격하기 전까지 기존 버전이 유지된다.

## 작업공간 이동 및 기존 원장 전환

이 버전부터 작업공간 경로와 원장 파일 식별값이 바뀌면 실행을 보류한다. 이전 버전에서 처음 전환할 때에는 신뢰하는 원본의 백업과 최신 권한을 확인한 뒤 해당 위치에서만 `python -I axi.pyz authority --enroll-existing`을 한 번 실행한다. 새 원장은 자동 등록된다.

1. 신뢰하는 원본에서 `python -I axi.pyz authority`로 받은 authority 값을 백업과 별도로 보관한다. 승인·철회·자료 변경 후 갱신한다. 다른 실행을 종료하고 .axi 전체를 복사한다.
2. 새 위치의 빈 작업공간에서 파일별 해시와 최신 권한을 직접 확인한다. 확인할 수 없다면 실행을 보류한다. 원본에서 받은 최신 확인값으로 `python -I axi.pyz restore --authority VALUE --approve`를 실행한다.
3. 새로 출력한 확인값을 보관한다. 원본과 새 사본을 동시에 변경하지 않는다. 서명·암호화·자동 동기화는 제공하지 않는다. 오래된 확인값과 같은 시점의 백업을 함께 사용하거나 기존 파일을 제자리에서 덮어쓴 경우 이후의 철회를 자동으로 알 수 없다. 구버전은 이 검사를 수행하지 않는다.

작업대에서는 **작업공간** 메뉴의 **권한 확인값 표시**, **사본 복원 승인**, **구버전 원본 등록**을 사용한다. 복원 승인을 취소하면 사본의 작업 목록은 비어 있다. 다른 프로세스의 작업도 먼저 종료한다.

## 자동 경로 선택

작업대는 **자동 선택**이 기본이다. `python -I axi.pyz run ID --auto`는 모델 없이 실행한다. `python -I axi.pyz run ID --auto MODEL_ID`는 합성 JSON 변환에서 승인된 식이 없거나 해당 식의 실행이 실패한 경우 한 번의 로컬 모델 요청을 허용한다. 새 식은 미검증 상태로 기록되며 자동 승격하지 않는다. 정산, 표, 자료 대조, 코드 검수, 주문 처리에는 모델을 호출하지 않는다.

기존 실행은 자동 선택을 끄거나 CLI에서 --auto를 생략한다. 정산 모델을 명시적으로 시험하려면 `python -I axi.pyz run ID --model MODEL_ID`를 쓴다. 지정한 패키지는 기존 node run으로 실행한다. 자동 선택의 HOLD는 종료 코드 3이며, 결과와 선택 이유는 report --run ID로 확인한다.

## 확인한 결과 재사용

1. 승인된 backend.transform 계산식으로 **자동 선택** 실행을 완료한다. 평가 기록의 route가 L2인 원본 실행을 고른다.
2. 별도로 검증한 정답 JSON(예시 `{"value":130}`)을 준비한다. 작업대 **결과 재사용 → 정답 파일로 결과 확인**에서 파일과 UTC 만료일을 지정하고 승인한다. CLI는 `python -I axi.pyz experience confirm-result ID --expected FILE --through YYYY-MM-DD`다. 스스로 생성한 답을 정답으로 간주하지 않는다.
3. 실행 명세 전체와 승인 버전 및 승인 이력이 그대로이면 만료일을 포함해 L0에서 결과를 재사용한다. 실행별 새 작업공간에 다시 쓰고 검사한다. 직접 실행과 명시적 패키지 실행은 기존 방식을 유지한다.
4. 원본 실행을 선택하고 **결과 재사용 철회**를 누르거나 `python -I axi.pyz experience withdraw-result ID`를 실행한다. 결과 확인과 철회 때마다 백업용 권한 확인값을 갱신한다. 계산식 승인은 따로 관리한다.

정답이 달라졌다면 결과 재사용을 철회하고 기존 계산식의 적합성도 재검토한다. 이전 버전의 실행 기록에는 승인 시점 정보가 없어 새 자동 실행이 필요하다.

## Backend40 실행 기록 재검사

실행 직후 출력의 run_id와 evidence를 작업 폴더 외부에 별도로 보관한다. 같은 버전의 공개 자료를 준비하고 `python -I axi.pyz inspect-benchmark RUN_ID --evidence VALUE`로 대조한다. 별도 자료 폴더를 썼다면 --corpus로 지정한다. 이 명령은 모델 호출 없이 manifest.json, results.jsonl, summary.md와 시험 자료를 확인하고 실행 순서를 복원해 다시 집계한다. 불일치하거나 이전 실행에 확인값이 없으면 검사 성공으로 간주하지 않는다. 실패 시 종료 코드 3과 HOLD를 반환한다.

RECONCILED는 기록이 일치한다는 뜻이다. 미실행도 일치할 수 있다. counts와 hold를 확인한다. 답의 정확성 재평가, 외부 서명, 서버 인증은 포함하지 않는다. 변경된 보고서 안에서 확인값도 함께 가져오면 외부 대조 효과가 사라진다.

## 버전별 누적 시간

경험 관리의 costs.lifecycle과 CLI experience details에서 원본 실행 ID, 버전 본문의 JSON 바이트 수, 최초 활성화까지 시간, 등록 작업 시간과 누적 시간을 확인한다. operation_ns는 각 조작 시작부터 이력 추가 직전까지의 나노초다. 원본과 재사용의 attempt_ns와 합산한 accounted_ns는 끝까지 기록된 구간만 포함한다. 버전 교체로 자동 은퇴한 이력은 교체 조작에 포함한다. 이전 버전에 시간 정보가 없으면 해당 합계는 null이다.

같은 원본을 여러 버전으로 추출한 경우 source_run을 대조해 원본 비용을 한 번만 센다. 표시값에서 마지막 커밋, 사용자의 검토, 제출, 별도 결과 승인·철회, 실패·취소한 실행과 물리적 저장 비용 등은 빠진다. 전체 손익은 별도 실험으로 평가한다.

## 활성 계산식 재검증

최초 verify 때 사용한 정답 쌍 JSON을 별도로 보관한다. 새 입력과 독립 정답 3~64쌍을 같은 형식으로 준비한다. 원본 실행, 최초 검증 및 해당 버전의 이전 재검증에 쓴 입력은 제외한다. 정답 값이 최소 두 종류여야 한다. 각 파일은 65536바이트 이하다.

경험 관리에서 활성 변환을 선택하고 재검증을 누른 뒤 최초 파일과 새 파일을 순서대로 지정한다. 명령행에서는 `python -I axi.pyz experience revalidate NAME VERSION --original FIRST.json --checks NEW.json`을 실행한다.

- 입력 오류나 원본 불일치는 이력을 변경하지 않는다. 유효한 검증이 아니므로 기존 승인이 유지된다.
- 통과하면 기존 결과 재사용 승인은 만료된다. 필요한 경우 다시 계산하고 별도 정답으로 확인한다.
- 정답 불일치나 계산 오류가 나오면 해당 버전을 격리한다. 명령행 종료 코드는 3이다. 자동 복귀하지 않는다. 활성 상태 변경 후 백업용 권한 확인값을 갱신한다.
- errors의 번호는 0부터 센다. 틀린 입력과 독립 정답 원본은 사용자가 보관한다. 동일 계약의 후속 버전은 이 반례 쌍 모두를 기존 검증 파일에 추가해 검증해야 한다. 반례 외에 원본 실행과 다른 독립 사례 3개 이상이 필요하다. 전체 최대 512쌍이며 파일 크기 제한도 적용된다. 이전에 검증해 둔 버전이 새 반례를 검증하지 않았다면 승격과 복귀가 보류된다.

검증 자료의 정확성은 검토자가 확인한다. 잘못된 정답을 제출하면 이후 버전에도 영향을 준다. 등록부에는 반례의 입력과 정답 쌍에 대한 해시를 남긴다. 해시만으로 낮은 복잡도의 자료에 대한 비밀성이 보장되지는 않는다.

## 격리된 계산식으로 만든 결과 확인

경험 관리에서 격리·은퇴·철회한 변환 버전을 선택하고 영향 확인을 누른다. CLI는 `python -I axi.pyz experience impact NAME VERSION --limit 50`을 사용한다. 과거 완료된 원본 실행과 그 버전을 사용한 L2, L0, AXNODE 실행을 찾아 현재 승인된 다른 버전의 순수 계산식으로 다시 계산한다. 입력과 결과 값을 출력하지 않으며 과거 결과나 승인 이력을 쓰지 않는다. 외부에서 사용한 파일과 수동 복사본은 추적하지 않는다.

- SAME과 CHANGED는 저장 결과와 재계산 결과의 일치 여부다. 정답 판정은 별도다.
- NO_REPLACEMENT는 승인된 대체 버전이 없고, UNVERIFIED는 원본 확인 실패, RECHECK_FAILED는 다시 계산하지 못한 경우다. REVIEW 또는 HOLD는 종료 코드 3이다.
- 한 페이지는 최대 100건이다. next_after가 숫자이면 다음 결과 버튼 또는 --after 숫자로 이어간다. 각 페이지 상태는 해당 범위만 나타낸다. 페이지 간 activation 값이 바뀌면 최신 승인으로 처음부터 다시 확인한다.

## 여러 승인 계산식 연결

각 단계에 활성 상태인 backend.transform의 논리 ID가 필요하다. 아래 예시는 장바구니 계산식 승격 후 같은 계산식을 두 번 연결한다. 첫 번째 장바구니의 순액 8을 두 번째 장바구니의 할인액으로 적용해 22를 얻는다. 앞서 실행한 PowerShell의 $Draft.node를 사용한다. 새 파일을 만들 빈 작업 경로에서 실행한다.

```powershell
$Task = Get-Content fixtures/cart.json -Raw | ConvertFrom-Json
$Task.family = 'backend.pipeline'
$Task.evaluator_version = 'pipeline.v1'
$Task.requirements[0].acceptance_ref = 'pipeline.v1'
$Task.objective = 'Apply net credit to goods'
$Task.requirements[0].text = $Task.objective
$Task.case = @{
  inputs = @{ amounts = @(10,20); credits = @(5,4); discount = 1 }
  steps = @{
    credit = @{ node = $Draft.node; args = @{ prices = 'input.credits'; discount = 'input.discount' } }
    finish = @{ node = $Draft.node; args = @{ prices = 'input.amounts'; discount = 'step.credit' } }
  }
}
$Task | ConvertTo-Json -Depth 12 | Out-File pipeline.json -Encoding utf8 -NoClobber
$Pinned = python -I axi.pyz prepare-pipeline pipeline.json | ConvertFrom-Json
$Pinned.steps
$Run = python -I axi.pyz task submit --spec $Pinned.file | ConvertFrom-Json
python -I axi.pyz run $Run.run_id --auto
```

작업대의 계산식 연결 메뉴에서도 초안을 열고 버전을 검토해 대기열에 추가할 수 있다. 새 사본은 .axi/pipelines에 저장한다. 기존 버전이 바뀌었을 때는 원래 명세를 보존하고 `prepare-pipeline FILE --refresh` 또는 활성 버전으로 새 사본 준비를 사용한다. 사본을 검토한 뒤 별도로 실행한다.

입력은 input.이름, 앞선 결과는 step.이름으로 지정한다. 마지막 단계 이름은 finish다. 모든 단계가 최종 결과에 연결되어야 하고 순환을 허용하지 않는다. 단계 수는 constraints.budget 이하이며 최대 32개다. 계산식과 실행 환경, 권한이 맞아야 하고 외부 자료와 모델 호출은 허용하지 않는다. 모델이 검증 자료나 승인 권한을 제공하지 않는다.

각 단계의 값은 작업공간 원장에 보관되며 민감한 실자료를 쓰지 않는다. 완료한 실행의 중간값만 이력과 대조해 재사용한다. 버전이나 승인이 바뀌면 해당 단계와 의존 단계의 재사용을 막는다. 입력 변경으로 중간값이 그대로면 그 이후는 재사용할 수 있다. 일시정지·취소는 단계 경계에 적용한다. 강제 종료 후에는 아래 연결 작업 복구 절차를 따른다.

## 중단된 연결 작업 복구

이 버전으로 시작한 backend.pipeline 작업에 적용한다. 이전과 같은 실행본과 신뢰하는 동일 작업공간에서 복구한다. 작업대의 대기열에서 중단된 작업을 선택하고 계산식 연결 메뉴의 중단된 연결 작업 복구를 누른다. 명령행에서는 다음 명령을 사용한다.

```powershell
python -I axi.pyz report --run $Run.run_id
python -I axi.pyz run $Run.run_id --resume-pipeline
```

- 실행 중인 작업에는 동시에 진입할 수 없다. 프로세스가 종료된 RUNNING, EVALUATING, FAILED 상태의 연결 작업만 대상이다. 일시정지 중이면 먼저 계속을 누른다. 완료·취소·보류된 작업을 복구 명령으로 다시 실행할 수 없다.
- 단계마다 원장에 진행 상태를 기록한다. 강제 종료 전 저장된 단계는 같은 실행에서만 읽는다. 복구 결과 steps의 restored는 중단된 실행에서 복원한 경우, reused_run은 이전 완료 작업에서 값을 가져온 경우다. 중단 전에 이미 가져온 값은 둘 다 표시될 수 있다.
- 버전이 비활성화되거나 승인 이력이 바뀌면 복구를 보류한다. 최신 명세를 확인하고 새 작업을 제출한다. 파일이 이미 존재할 때 내용이 다르면 덮어쓰지 않는다. 손상된 중간값과 출력은 임의로 수정하지 말고 보관한 원본과 대조한다.
- 이전 실행에서 실패한 원인이 그대로면 복구해도 다시 실패할 수 있다. 운영체제나 디스크 자체가 손상된 경우의 복원과 외부 쓰기 작업의 중복 방지는 포함하지 않는다.

경험 관리의 영향 확인에서 direct는 해당 버전을 사용한 단계, affected는 다시 살펴볼 단계, changed는 재계산 시 실제로 값이 달라진 단계다. 다른 단계의 승인이 바뀌면 OTHER_DEPENDENCY_CHANGED로 표시하고 비교를 보류한다. 기존 파일이나 과거 실행을 수정하지 않는다.

## 실행 기록과 저장 공간

작업대는 최근 활동 순서로 50건씩 보여 준다. 이전과 다음은 같은 시점의 목록을 탐색한다. 새로고침하면 최신 활동부터 다시 읽는다. 작업을 직접 선택해 실행하면 해당 작업의 현재 상태와 권한을 다시 확인한다.

`python -I axi.pyz queue --limit 50`의 next_before와 snapshot을 다음 조회의 --before와 --snapshot에 넣는다. next_before가 null이면 마지막 페이지다. 한 페이지 최대 100건이며 입력 데이터와 계산식은 목록에 넣지 않는다.

연결 작업이 완료되면 1024바이트 이상의 같은 JSON 중간값을 원장 안에 한 번만 저장한다. 기존에 값 전체를 저장한 기록은 그대로 읽는다. 큰 값은 zlib 압축으로 128바이트를 초과해 절약되는 경우에만 압축한다. 읽을 때는 압축 해제 후 32768바이트 한도와 원본 확인값을 대조한다. 과거 기록을 삭제하거나 자동으로 변환하지 않는다. 새 형식으로 기록한 작업공간을 이전 실행본에서 열지 않는다. 다운그레이드 전에는 기존 버전으로 보관한 사본을 사용한다.

`python -I axi.pyz audit`의 pipeline_storage에서 logical_bytes는 중간값을 모두 펼친 크기, stored_bytes는 저장된 본문(압축 포함)과 참조 문자열 크기다. SQLite 색인, 다른 원장 자료와 파일시스템 사용량은 빠진다. 참조가 끊기거나 공유한 원본이 손상된 경우 해당 합계는 미확인으로 남기고 검수를 보류한다.

## 다른 폴더로 작업공간 옮기기

다른 AXI 실행과 파일 편집을 멈춘다. 원본 폴더에서 작업공간 메뉴의 백업 만들기를 누르거나 아래 명령을 실행한다.

```powershell
python -I axi.pyz snapshot create
```

CREATED 결과의 folder 전체를 복사한다. evidence와 최신 authority는 백업과 분리해 신뢰할 수 있는 곳에 보관한다. 권한 변경 후에는 다시 백업한다. 예전 백업과 예전 확인값을 함께 쓰면 이후의 승인 철회를 알 수 없다. 중단되어 CREATED를 받지 못한 폴더는 사용하지 않는다.

백업에는 .axi 작업 데이터만 들어간다. 암호화와 전자서명이 없으므로 민감한 자료를 넣지 않는다. 동일 버전 프로그램과 Python, 외부 모델은 별도로 준비한다. 원본과 복사본을 동시에 운영하지 않는다. 복원 공간을 확보하고 신뢰하는 개인 폴더에서만 실행한다. 목록은 최대 16 MiB이며 링크 파일은 허용하지 않는다.

작업공간 메뉴의 백업 대조로 복사본을 검사할 수 있다. 복원은 .axi가 없는 새 프로그램 폴더에서 일반 작업대를 열기 전에 실행한다. 아래 예시의 경로와 두 확인값을 실제 값으로 바꾼다.

```powershell
python -I axi.pyz snapshot verify "D:\AXI-backup-예시" --evidence 확인값 --authority 최신권한값
python -I axi.pyz snapshot restore "D:\AXI-backup-예시" --evidence 확인값 --authority 최신권한값 --approve
```

VERIFIED를 확인하고 복원한다. 그래픽 화면에서 복원하려면 위 두 명령 대신 `python -I axi.pyz ui --restore-snapshot`을 실행한다. BOUND 이후 새 authority를 따로 보관하고 새 위치에서 다시 백업한다. 대조 실패 시 원본과 최신 확인값을 확인한다. 기존 .axi는 삭제하지 않는다.

### 복원 중 프로그램이 꺼졌을 때

Windows 또는 renameat2의 덮어쓰기 방지를 지원하는 Linux에서 같은 폴더 안의 임시 공간에 새 위치를 미리 등록한 뒤 완성된 폴더를 .axi로 옮긴다. 기존 폴더가 비어 있어도 덮어쓰지 않는다.

- 대상에 .axi가 없으면 일반 작업대를 열기 전에 같은 백업과 최신 확인값으로 복원을 다시 실행한다.
- .axi가 있으면 복원을 반복하지 않는다. `python -I axi.pyz authority`로 CURRENT를 확인하고 `python -I axi.pyz audit`와 작업 기록을 대조한다. 이상이 있으면 해당 폴더를 보존하고 새 빈 폴더에서 신뢰하는 백업으로 재시도한다.
- 강제 종료 시 AXI-staging-으로 시작하는 폴더에 작업 내용이 남을 수 있다. 재시도는 이 폴더를 사용하거나 지우지 않는다. 다른 작업이 종료됐는지 확인하고 민감한 사본으로 취급한다. 전원 손실과 USB 강제 분리 시의 내구성은 미검증이다.

## 주문 이벤트를 여러 파일로 이어서 처리하기

합성 주문 기록만 사용한다. 외부 주문이나 결제를 실행하지 않는다. 최초 workflow.events.v1 명세를 실행하고 완료된 주문 기록을 선택한다. 작업대의 업무 이벤트 추가에서 다음 파일을 고른다. 예를 들어 기존 A 주문이 open이면 아래 내용을 next.json으로 저장한다.

```json
{"events":[{"id":"confirm-1","order":"A","state":"approved"}]}
```

`python -I axi.pyz append-workflow 원본실행ID next.json`으로도 접수할 수 있다. QUEUED면 반환된 새 run_id로 `python -I axi.pyz run 새실행ID --auto`를 실행한다. 이 명령은 원래 기록을 보존하고 새 작업에 전체 입력을 복사한다. 실행 전과 결과 저장 전에 바로 이전 작업의 결과물과 명세를 대조한다. 원래 예제 fixtures/workflow.events.json의 A는 이미 done이므로 새 주문 번호를 사용한다.

- EXISTING은 같은 후속 파일이 이미 접수된 경우다. UNCHANGED는 모두 동일한 이벤트를 재전송한 경우다.
- CONFLICT는 다른 후속 작업이 있는 경우다. 반환된 작업을 확인하고 그 작업이 완료된 뒤 해당 ID로 이어간다. 취소·실패·보류된 후속 작업은 새로 접수할 수 있다.
- ID가 같고 내용이 다르거나 순서가 맞지 않으면 전체 묶음을 거절한다. 입력 파일과 누적 명세는 각각 65,536바이트 이내로 제한한다. 누적 명세는 공백을 제거하고 비ASCII 문자를 이스케이프한 JSON 기준이다.

## 합성 Python 예제 검토와 표 저장

작업대의 Python 검토에서 UTF-8 파일을 선택한다. 원문이 작업 기록과 백업에 남으므로 공개 가능한 합성 예제만 사용한다. 접수된 작업을 실행하고 결과를 확인한 뒤 표 저장을 누른다. 검토 대상 코드는 실행하지 않는다. HTML에는 원문을 넣지 않고 줄 번호, 규칙 이름과 수정 안내를 담는다.

```powershell
python -I axi.pyz review-python example.py --synthetic
python -I axi.pyz run 접수ID --auto
python -I axi.pyz export-table --run 접수ID
```

qa.python.v2는 변경 가능한 리터럴 기본값, 예외 종류 없는 except, 비어 있지 않음이 확실한 튜플의 assert, 딕셔너리 내부 중복 상수 키, 문자열·숫자 등 리터럴과 is 또는 is not 비교를 점검한다. 동적으로 계산한 값과 이름의 의미는 추정하지 않는다. 지적이 없어도 프로그램의 정확성을 보장하지 않는다. 기존 qa.python.v1 명세는 원래 두 규칙을 사용하며 검토표 내보내기를 지원하지 않는다.

입력 상한은 12,000자다. 검토 결과가 200건을 넘으면 HTML 내보내기를 중단한다. 전체 목록은 결과 JSON에서 확인할 수 있다. 별도 frontend.table.v1 표 입력에서 널 문자는 허용하지 않는다.

## 실행 현황

작업대의 실행 현황을 열면 최근 활동 순으로 한 페이지당 최대 50개 작업의 마지막 상태를 분야별로 볼 수 있다. 상단은 현재 페이지 전체 집계다. 아래에서 보류·실패·검수 필요만 표시하거나 행을 두 번 눌러 작업대의 최신 기록을 확인한다. 이전과 다음은 같은 시점의 영수증을 유지한다. 새로고침은 최신 상태를 읽는다.

```powershell
python -I axi.pyz activity --limit 50
```

다음 페이지는 결과의 next_before와 snapshot을 각각 --before와 --snapshot에 넣고 같은 limit으로 조회한다. 최대 100개다. 종료 코드 3은 기록 또는 작업공간 검수가 필요한 경우다. CHECK 상태에서는 개별 UNVERIFIED 항목과 함께 정상 항목도 반환한다. 기록이 바뀌거나 파일이 손상되면 같은 시점의 영수증도 현재 검수 결과가 달라질 수 있다.

시간은 측정된 마지막 시도만 집계한다. 호출 수는 기록이 남아 있는 작업의 합계다. 괄호는 해당 지표가 기록된 작업 수다. 측정값이 없으면 — 또는 null로 표시한다. 완료는 실행 상태다. 정답 여부와 분야별 성능은 별도 실험이 필요하다. 실패와 보류 사유는 입력 원문 대신 미리 정한 분류만 보여준다.

## 보류된 계산 작업을 모델 없이 다시 접수하기

자동 선택에서 승인된 계산식이나 모델이 없었거나 모델 호출 문제로 보류된 backend.transform 작업에 적용한다. 원본과 일치하는 계산식이 검증·승격된 뒤 작업대에서 원본을 선택하고 보류 재확인을 누른다. 표시된 경로와 버전을 검토한 뒤 승인하면 새 대기 작업을 만든다. 실행은 별도로 누른다.

```powershell
python -I axi.pyz retry-held 원본ID
python -I axi.pyz retry-held 원본ID --approve 확인값
python -I axi.pyz run 새실행ID --auto
```

첫 명령은 읽기 전용이다. READY는 해당 시점에 승인된 경로가 있다는 뜻이다. 실제 입력의 계산 성공 여부는 실행 후 확인한다. plan의 L0은 확인된 결과, L2는 승인 계산식이다. evidence가 두 번째 명령에 넣을 확인값이다. 승인 조건이 변경되면 처음부터 다시 확인한다. 새 작업은 원본의 명세와 권한을 그대로 사용한다. 임의 계산식·모델·노드 실행을 허용하지 않는다. 자동 선택에 모델 ID가 있어도 이 작업에서 호출하지 않는다.

EXISTING이면 앞서 만든 작업을 확인한다. 취소·실패·보류 후에는 최초 원본에서 다시 확인한다. 기존 확인값은 재사용할 수 없다. HOLD일 때는 자동으로 실행하지 않는다. 쓰기 권한이 없거나 자료가 충돌한 경우는 원인부터 직접 검토한다. 이전 기록의 상태는 바꾸지 않는다.

### 입력 검사와 보류 목록

`python -I axi.pyz scan-held --limit 10`으로 최근 보류 기록을 1~25건씩 확인한다. 다음 페이지는 결과의 next_before를 --before에 넣는다. 목록을 읽을 때마다 현재 승인 상태를 대조한다. READY 항목의 held_id와 evidence를 retry-held 명령에 사용한다. 목록 확인만으로 작업이 접수되거나 결과 파일이 생성되지는 않는다.

재확인과 승인 요청은 각각 현재 입력을 검사한다. L2는 제한된 계산기로 실제 입력을 계산하고 L0는 기존에 확인한 결과물을 대조한다. 입력 검사에는 별도 시간이 들며 check.elapsed_ns는 이 검사만의 시간이다. 결과의 확인값과 실제 실행 결과가 일치해야 저장한다. 검사 도입 전 대기 중이던 작업은 기존 승인 경로를 유지한다. 이전 버전에서 발급받아 아직 접수하지 않은 확인값은 다시 발급받는다.

검사 통과는 실행 가능하다는 뜻이다. 계산식이 문제 의도를 충족하는지는 정답과 별도로 비교해야 한다. 입력 자료형, 키나 인덱스 누락, 산술 오류, 자원 한도 등으로 계산하지 못한 경우 원본은 보류 상태로 남는다.

## 완료한 계산에 오답이 발견된 경우

현재 승인된 순수 계산식으로 실행한 L2 또는 확인한 결과를 재사용한 L0 작업을 선택한다. 입력과 독립적으로 검증한 정답을 예컨대 `{"value": 8}`처럼 UTF-8 JSON으로 준비한다. 작업대의 결과 재사용 메뉴에서 오답 대조 및 격리를 선택한다. 일치하거나 대조가 불가능하면 승인 상태는 그대로다. 불일치 시 정답이 확실한 경우에만 격리를 승인한다.

```powershell
python -I axi.pyz experience counterexample 실행ID --expected answer.json
python -I axi.pyz experience counterexample 실행ID --expected answer.json --approve 확인값
```

첫 명령은 원본 명세·완료 기록·결과 파일·현재 승인 버전을 대조하고 다시 계산한다. MATCH는 일치, MISMATCH는 불일치, HOLD는 대조 보류다. MISMATCH와 HOLD의 종료 코드는 3이다. 두 번째 명령에 MISMATCH의 evidence를 넣는다. 실행이나 정답이 달라지면 다시 확인한다. QUARANTINED가 되면 해당 버전의 자동 사용을 중단한다. 원본 작업은 남는다. 기존 결과는 영향 확인에서 별도로 검토하고 작업공간을 새로 백업한다.

정답의 신뢰성은 사용자가 판단한다. 잘못 등록한 정답도 이후 필수 검사로 남고 자동으로 수정되지 않는다. 격리 이력에는 원문 대신 확인값을 기록한다. 원본 실행 ID와 정답 파일을 따로 보관한다. 수정본을 새로 추출한 뒤 기본 검사 파일과 함께 사용한다.

```powershell
python -I axi.pyz experience verify 노드 새버전 --checks checks.json --correction 실행ID answer.json
```

여러 반례는 --correction을 반복하거나 검사 파일에 직접 포함한다. 같은 사례를 두 번 넣지 않는다. 반례 외에 원본과 다른 독립 검사 3쌍 이상이 필요하다. 최초 검증 묶음으로 다시 검증할 때는 기본 검사 뒤에 같은 순서로 반례를 합친 전체 묶음을 사용한다. 검증 후 승격은 별도다. 승인 이력이 바뀐 작업이나 직접 입력한 미승인 계산식에는 이 격리 절차를 적용하지 않는다.

## 격리된 계산식에서 수정 후보 찾기

작업대에서 오답을 낸 원본 작업을 선택하고 경험 관리에서 격리된 계산식의 수정 후보를 누른다. 해당 버전의 최초 검증 묶음과 독립 정답 파일을 선택한다. 승인하면 새 초안으로만 저장된다. 격리된 버전은 유지한다. 여러 반례가 있으면 명령행에서 --correction을 반복한다.

```powershell
python -I axi.pyz experience repair 노드 버전 --original original.json --correction 실행ID answer.json
python -I axi.pyz experience repair 노드 버전 --original original.json --correction 실행ID answer.json --approve 확인값
python -I axi.pyz experience verify 노드 새버전 --checks expanded.json --correction 실행ID answer.json
```

original.json은 최초 검증에 쓴 검사 순서와 내용 그대로 준비한다. 이미 포함된 반례는 중복해서 넣지 않는다. 이전에 승인된 적이 있고 현재 격리된 순수 변환식에서만 사용한다. 같은 노드에 현재 활성 버전이 없어야 한다. 탐색에는 최초 검사와 전체 필수 반례를 합해 최대 48쌍을 쓴다. 조건식에서 한쪽 가지 선택, 산술·비교 연산자 교체, min과 max 교체 중 한 곳만 바꾼다. 후보가 32개를 넘거나 통과 후보가 없거나 여러 개면 보류한다.

PROPOSED가 표시되면 식을 검토한다. evidence를 승인에 사용하면 DRAFT가 만들어진다. 검증할 때 expanded.json은 original.json에 새로운 독립 사례 3쌍 이상을 추가한 파일이다. 반례는 위 명령처럼 따로 전달하거나 파일에 포함한다. 이전 사례를 삭제하거나 바꿀 수 없다. 자동 생성한 식도 일반 검증과 별도 승격을 거쳐야 한다. 실제 문제의 정답 여부는 사용자가 검토한다.

### 수정 초안의 조건 분기 검사

자동 수정한 식에 조건식이 남아 있으면 검증 묶음 전체에서 각 조건의 양쪽 결과를 모두 실행해야 한다. 예를 들어 금액이 0 이상인 경우와 음수인 경우를 나누는 식에는 음수 입력도 넣는다. 중첩된 조건도 각각 확인한다. 정답이 모두 맞아도 빠진 분기가 있으면 초안을 유지한다. 입력과 정답을 추가해 다시 검증한다. 조건에 도달할 수 없다면 초안을 자동 승격하지 않는다. 오답이 하나라도 나오면 격리한다. 이 검사는 조건식에 한정되며 모든 입력에서의 정확성을 보증하지 않는다.

명령행에서 미실행 분기가 남으면 종료 코드 3과 HOLD, 사유 untested_conditional_arms를 반환한다. missing은 빠진 분기 수이고 total은 조건식의 전체 분기 수다.

### 재검증에서 격리된 계산식 수정

개별 오답 실행 ID가 없어도 작업대의 경험 관리에서 격리된 버전을 선택하고 수정 후보를 누를 수 있다. 첫 파일은 해당 버전의 최초 검증 전체 묶음이고 둘째는 격리 당시 사용한 재검증 파일 전체다. 맞힌 쌍도 유지하고 배열 순서를 바꾸지 않는다. 두 파일 합계 48쌍 이하, 각 파일 65536바이트 이하에서 지원한다.

```sh
python -I axi.pyz experience repair NAME VERSION --original FIRST.json --failed-checks FAILED.json
```

후보가 하나이면 식을 검토한 뒤 같은 명령에 `--approve EVIDENCE`를 추가해 초안을 만든다. 개별 실행의 별도 정답을 받는 `--correction`과 함께 쓰지 않는다. 최초 검증, 실패한 재검증, 독립적인 새 검사 3쌍 이상을 차례로 한 배열에 합쳐 새 버전을 검증한다. 기존 재검증에 쓰인 입력은 새 검사 수에 포함하지 않는다. 승격 후 다음 재검증에서는 방금 합친 전체 파일이 최초 검증 묶음이다. 이전 재검증 파일도 별도로 보관한다.
