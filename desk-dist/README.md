# AXI 0.9.1 개인 작업실

[Windows x64 ZIP · 13.24 MB](https://github.com/hibi89/IL-LABS-VonNeumann/raw/7f5f5db7731c32d534cc9c74cd68f7ef17278164/desk-dist/0.9.1/AXI-Windows-x64.zip) · [SHA-256](0.9.1/SHA256SUMS.txt) · [사용 설명서](../packaging/desk/START.md) · [시험 결과](../reports/53183440785/summary.md) · [Python 3.11 + Tk용 ZIP](https://github.com/hibi89/IL-LABS-VonNeumann/raw/7f5f5db7731c32d534cc9c74cd68f7ef17278164/desk-dist/0.9.1/AXI-Python.zip)

새 폴더에 ZIP을 모두 풀고 **AXI.exe**를 엽니다. 시작 메뉴에 추가하려면 **Install.cmd**를 실행합니다. Windows용 ZIP에는 Python 실행 환경이 포함됩니다. 연구용으로 코드 서명이 없습니다. 보안 경고가 뜨면 출처와 SHA-256을 확인하세요. 보안 기능을 끌 필요가 없습니다.

## 첫 업무에서 결과를 확인하는 법

모델 선택을 비워 두고 **중복 정산**을 고릅니다. 요청에 “거래처별로 전표 번호를 따로 세 줘”를 쓰고 자료에 아래 네 행을 붙여 넣으세요.

```csv
거래처,전표,금액
가,A,100
가,A,100
나,A,100
나,B,50
```

**검토 시작**을 누르면 합계 250, 3건입니다. 두 번째 가,A의 금액만 110으로 바꾸면 같은 거래의 금액이 충돌합니다. 이때 결과를 확정하지 않고 보류하는지 확인하세요.

### 파일로 직접 확인하기

아래 세 파일은 [작업실 회귀 시험](../tests/test_desk.py)의 합성 입력과 같습니다. 링크를 저장한 뒤 **파일 선택**에서 열 수 있습니다.

| 파일 | 요청과 조작 | 예상 결과 |
|---|---|---|
| [01.csv](https://github.com/hibi89/IL-LABS-VonNeumann/raw/51a7c7a9f810f34abc5aa9ad16da09a91f3eb58f/desk-dist/0.9.1/examples/01.csv) | 거래처별로 전표 번호를 따로 세 줘 → 검토 시작 → 경험 승인 | 합계 250, 3건 |
| [02.csv](https://github.com/hibi89/IL-LABS-VonNeumann/raw/51a7c7a9f810f34abc5aa9ad16da09a91f3eb58f/desk-dist/0.9.1/examples/02.csv) | 새 업무에서 파일을 열고 승인 경험 선택 → 지난번처럼 → 검토 시작 | 바뀐 금액을 다시 계산해 277, 3건 |
| [03.csv](https://github.com/hibi89/IL-LABS-VonNeumann/raw/51a7c7a9f810f34abc5aa9ad16da09a91f3eb58f/desk-dist/0.9.1/examples/03.csv) | 01과 같은 정산 요청으로 검토 | 같은 거래처와 전표에 100과 101이 있어 합계 보류 |

**정산 코드 A · B → 예 → 검토 시작 → 사본 저장 → 경험 승인 → 사본 복구** 순서로 검토합니다. 다시 **정산 코드 A · B → 아니요**를 고르면 B에서 필드명이 바뀌어도 승인된 기준을 적용해 볼 수 있습니다. 사본과 원본은 분리됩니다. 이 기능은 제공된 두 예제에 한정됩니다.

![AXI가 80점 경계값을 예시와 대조하는 화면. Ubuntu 시험 환경에서 촬영](0.9.1/preview.png)

## 오프라인 사용과 자료 보관

- 표 검산, 지정 문구 교체, 지원하는 Python 식 수정에는 모델 다운로드가 필요 없습니다. 대기 작업은 재실행 후 직접 이어갈 수 있습니다.
- 문서 요약과 초안에 쓸 **4B 모델 준비**는 선택 사항입니다. 최초에 약 2.51 GB를 받아 지문을 확인합니다. 이후 **로컬 초안**과 **Qwen3-4B · AXI**를 골라 사용합니다. CPU용이며 모델 초안은 직접 검토해야 합니다.
- 입력과 작업 기록은 현재 사용자 계정의 `%LOCALAPPDATA%\IL-LABS\AXI\workspace-v1`에 평문으로 저장됩니다. 민감한 자료는 넣지 마세요. 모델 파일은 별도 models 폴더에 있습니다. [제거·백업 방법과 입력 제한](../packaging/desk/START.md)을 확인하세요.
