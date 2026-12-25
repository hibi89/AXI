# AXI · Windows 오프라인 연구용 패키지

Python 3.11과 기본 tkinter, PowerShell 5.1을 준비한다. 외부 Python 패키지와 모델은 기본 데모에 필요 없다. 아직 실기기 인수 전이며 합성 데이터만 사용한다. 별도 계정의 신뢰할 수 있는 개인 폴더에서 작업한다. 출처를 확인하고 압축을 풀기 전에 ZIP SHA-256을 해당 소스 CI 기록과 대조한다. 해시 검사는 서명을 대신하지 않는다.

소스 체크아웃에서는 루트에서 `python -I packaging/build.py AXI.zip`으로 만든다. 새 파일에만 저장한다. ZIP을 새 폴더에 풀고 그 폴더에서 실행한다. PowerShell 정책을 변경할 필요가 없는 직접 실행도 지원한다.

```powershell
python -I axi.pyz doctor
python -I axi.pyz ui
```

작업대의 명세 열기에서 fixtures/settlement.json을 골라 계약을 확인한 뒤 실행과 결과를 누른다. 정상 합계는 150이다. CLI 직접 실행은 현재 폴더의 .axi 디렉터리를 쓴다. 보유 모델 호출은 별도 선택이며 기본 동작은 오프라인이다.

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
