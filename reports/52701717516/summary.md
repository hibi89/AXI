# DEMO-A · 정산 수정안과 경험 재사용

[후보 de4d81d](https://github.com/hibi89/IL-LABS-VonNeumann/tree/de4d81d1bbf60d0c0b10fc3a036c996a920f65a6) · [MVP ZIP](https://github.com/hibi89/IL-LABS-VonNeumann/raw/de4d81d1bbf60d0c0b10fc3a036c996a920f65a6/mvp-dist/AXI-MVP.zip) · [실행법](../../MVP.md) · [GitHub Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52701717516)

## 전체 회귀

동일 후보 de4d81d · Python 3.11 · [생략한 시험과 사유](skips.json)

|실행|검사 수|통과|생략|실패|
|---|---:|---:|---:|---:|
|[Windows Server 2022](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52701717516/job/163102478296)|519|518|1|0|
|[Ubuntu 24.04](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52701717516/job/163102478348)|519|442|77|0|

Windows에서는 심볼릭 링크 생성 권한 차이로 한 건을 생략했다. Ubuntu의 데스크톱·Windows 전용 검사 등은 별도 목록으로 남겼다. 두 환경의 합성 ZIP 실행과 전체 회귀 작업 4개가 모두 성공했다.

## 재현

Python 3.11에서 ZIP 전체를 푼 뒤 `python -I -B -X utf8 mvp.py`를 실행한다. Windows의 `AXI-MVP.cmd`는 같은 명령에 --open을 추가해 성공한 보고서를 기본 브라우저로 연다. CI는 브라우저를 열지 않고 보고서와 근거 파일을 읽어 검사했다. Windows 배치 더블클릭과 실제 사용자 환경은 미검증이다.

### 후보 ZIP

- 725,817바이트 · 53개 파일 · SHA-256 `7cd69b28ddee834ea04199f5f6278682d72ab4925a896065b2e82afdbe088272`
- [Windows Server 2022](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52701717516/job/163102477939) · [원자료](windows.json)
- [Ubuntu 24.04](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52701717516/job/163102478226) · [원자료](ubuntu.json)
- 두 곳에서 [검사기](../../ci/check_mvp.py)가 같은 소스 목록으로 ZIP을 재구성해 바이트 일치와 CRC를 확인했다. 한글·공백 경로에 압축을 풀어 미리보기 4종과 전체 보고서 생성을 실행했다. 두 환경의 입력별 판정과 값이 24쌍 일치한다. 한 환경당 8개 공개 예제의 세 변형이다. 작업 ID와 판본 본문 해시는 실행마다 달라질 수 있다.
- 인수 범위는 압축 해제 뒤 실행한 합성 시험이다. 로컬 HTML과 JSON 산출물은 테스트용이다. 실제 네트워크 분리·GPU·독립 검토는 별도다.

## 확인한 동작

MVP 안에서 시험한 기존 런타임의 임시 ZIP SHA-256 `aaa2518d8dee8b5ffe04cc820b4cd526c59d3b5cd91708645ed768f4542b7e30`. 압축본 내부 axi.pyz로 A·B 변경안, 모호한 요청과 지원 밖 문구를 확인했다. 설치형 배포 검증은 별도다.

- A에서 생성한 변경안의 두 파일 지문을 고정 대상과 대조했다. 첫 교체 후 종료 코드 83, 복구 후 원문 일치, 후속 편집 감지 시 복원 거절을 확인했다. 승인은 합성 대역이다.
- A 원본과 수정본에 네 입력을 각각 넣었다. 단일 거래처만으로는 후보가 둘이라 CHOOSE다. 서로 다른 거래처가 같은 전표를 쓰면 두 정책이 갈린다. 두 가지로 한정된 규칙 중 하나를 추론하고 별도 검증 후 임시 원장에 승격했다. 학습용 행은 B의 채점 입력과 다르다.
- B는 JSON과 별도 열 이름을 쓴다. 열 대응은 수동 지정이다. 임시 원장에 승인한 두 파일의 이름이 같아도 ID·별칭·조건으로 판별한다. 같은 후보의 사본이 둘이면 선택을 요구한다. 동일 본문으로 복귀해도 이전 활성화의 미리보기는 거절한다.
- B의 지정 AXNODE 경로 24건이 공개 기대값과 일치했다. 정상 18건, 금액 충돌 6건이다. B의 Python 프로그램 수정 시험은 이와 별개로 아래 네 입력을 확인했다. 생성한 결과 지문과 대조한 고정 프로그램만 실행했다.

|B 예제|수정 전|수정 후 합계·건수|
|---|---|---|
|D03|150 · 2|250 · 3|
|D05|보류|270 · 3|
|D06|보류|보류 · 합계와 건수 없음|
|D08|보류|150 · 3|

## 실패와 재검증

1. [50da1ff](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52699609882)에서 미리보기 후 파일 목록 동일 검사가 실패했다. 새 검사에서 읽기 전용 SQLite 연결 직전 WAL 부재, 연결 후 0바이트를 관측했다. 같은 읽기 조건에서 논리 원장과 저장 파일 바이트를 비교한다. 공유 메모리 색인은 제외한다. 파일 생성이 전혀 없었다고 주장하지 않는다.
2. [6295ebb](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52699958134)에서 기존 transfer 모듈과 이름이 충돌해 내보내기 시험이 실패했다. 4e60582에서도 해당 실패가 남았다. [71a3ce4](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52700406144)에서 원문 복원과 lesson_bridge 분리 후 Ubuntu와 Windows 전체 검사에 통과했다.
3. 전체 검사 종료까지 첫 실패를 기다리던 병목을 줄이기 위해 기존 CI의 Ubuntu에서 독립된 DEMO-A 작업을 추가했다. [e656faf](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52700654488)의 해당 작업은 14초였다. 전체 회귀 검사는 그대로 유지한다.

## 남은 경계

모델 추론, 임의 프로젝트 수정, 실제 편집기 승인, 독립 검증, GPU·USB·실물 단절은 미실행이다. A에서 얻은 규칙으로 B의 계산을 확인했지만 B의 변경안을 자동으로 승인하거나 일반 프로젝트에서 실행하지 않는다. 미지 과제 성능이나 시간 단축률은 산출하지 않는다.

### 비용과 제한

- 첫 기준 커밋부터 압축본 양쪽 실행 확인까지의 경과 시간은 구현·대기·시험이 겹친 값이다. 최종 제품 작업시간으로 외삽하지 않는다.
- 모델 호출을 금지한 결정적 예제다. 추론 토큰·전력·비용 개선은 미측정이다. 전이 규칙은 두 후보 중 하나로 제한했고, 두 번째 프로젝트의 코드 수정은 규칙 기반 미리보기와 고정 코드 지문 대조다. 임의의 코드를 실행하지 않는다.
- `--expect-preview`는 새 실행 시 명세·본문·승인 회차를 묶는 선택적 변경 감지 값이다. 독립된 승인 수단이 아니다. 작업대에서 미리보기와 일반 실행이 자동으로 묶이지 않는다. 이 경계는 후속 시험 대상이다.