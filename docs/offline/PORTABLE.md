# Windows 개인용 휴대 폴더 만들기

인터넷이 연결될 때 미리 준비한다. 기본 AXI ZIP은 Python 설치가 필요하다. [ZIP에 포함한 준비 방법](../../packaging/OFFLINE.md) 또는 아래 소스 체크아웃 방식을 선택한다. 두 방식 모두 신뢰하는 Windows용 CPython 3.11 기본 설치본에서 Python과 Tk가 들어 있는 개인용 폴더를 만든다. 실행 파일을 다운로드하거나 모델을 넣지 않는다. Windows 표준 구성 요소는 여전히 필요하다.

## 준비

새로 설치한 깨끗한 개인용 CPython 3.11과 Tcl/Tk가 필요하다. 파이썬 기본 라이브러리에 개인 파일이나 수정본을 추가한 설치는 사용하지 않는다. 도구는 기본 라이브러리와 Tcl/Tk에서 파일을 복사하며 설치본의 출처나 파일별 배포 권리를 검증하지 않는다. 사용자 패키지와 가상환경은 대상에서 제외한다. 만든 폴더는 개인용으로만 보관하며 공개 업로드하지 않는다.

신뢰하는 소스의 루트에서 기존에 없는 폴더를 지정한다. 아래의 D 드라이브 경로와 확인값은 예시다.

```powershell
python -I -B packaging/portable.py "D:\AXI-Travel"
python -I -B packaging/portable.py "D:\AXI-Travel" --verify INVENTORY_SHA256
```

첫 실행의 VERIFIED는 복사한 바이트와 목록이 맞는다는 뜻이다. inventory 값을 폴더 밖에 보관하고 두 번째 명령의 INVENTORY_SHA256에 넣는다. 이동 후에도 신뢰하는 별도 Python과 도구로 다시 확인한다. 실패하면 실행하지 않는다. 생성 실패로 남은 폴더에는 덮어쓰지 않는다. 바이트 대조만으로 처음 받은 소스의 신뢰 여부를 판정할 수 없다.

## 오프라인에서 사용

- 폴더 전체를 새 위치에 복사한다. 실행 전에 원본과 복사본의 inventory 값을 대조한다. 자동 실행은 없다.
- 같은 폴더의 명령 프롬프트에서 Check.cmd로 점검한다. BASIC_ONLY, desktop PASS, database PASS와 기본 다섯 과제 결과를 확인한다. 모델이 없어도 이 검사를 수행할 수 있다.
- AXI.cmd를 직접 열면 작업대가 시작된다. 합성 장바구니는 app 안의 fixtures/cart.json을 선택한다. 프로그램은 이 폴더 아래 .axi에 작업 상태를 남긴다. 쓰기 권한이 있는 위치에서만 사용한다.
- inventory는 앱과 실행 환경을 대조한다. 사용자 작업공간 .axi 내용은 별도 관리한다. 사용한 폴더를 그대로 복제해 승인까지 옮기지 않는다. 새 실행 폴더와 [스냅샷 복원](READINESS.md)을 이용하고, 다른 장소에 남을 수 있는 임시 파일 및 사용자 데이터에 주의한다.
- 앱을 모두 닫고 쓰기가 끝난 뒤 장치를 안전하게 분리한다. 물리 USB, 완전한 망 단절, 재부팅 및 별도 PC는 실제 장치에서 확인해야 한다.

## 대상 PC에 Python이 없는 경우

출발지에서 inventory 값과 신뢰하는 [PowerShell 검사 도구](../../packaging/verify-portable.ps1)를 휴대 폴더와 분리해 보관한다. 대상 PC의 Windows PowerShell 5.1에서 먼저 검사한다. 폴더 안에 있는 스크립트나 확인값으로 대체하지 않는다. 아래 경로와 INVENTORY_SHA256은 실제 값으로 바꾼다.

```powershell
& "C:\Trusted\verify-portable.ps1" -Folder "D:\AXI-Travel" -Inventory "INVENTORY_SHA256"
```

검사 도구는 대상의 Python이나 AXI를 시작하지 않는다. VERIFIED와 원래 파일 수, inventory 값이 일치할 때만 진행한다. HOLD, 스크립트 정책 차단, 누락 또는 불일치 시 실행하지 않는다. 실행 정책을 낮추지 않는다. 루트 및 프로그램 폴더 안의 링크나 재분석 지점은 거절한다. .axi 내부의 작업 자료와 검사 이후의 변경은 별도로 관리한다.

## 사본마다 승인 상태 확인

[승인 변경 실험](../../reports/51945635837/summary.md)에서 사본이 철회한 규칙은 원본에서 계속 승인 상태였다. 이동 후 사용 전 각 기기에서 최신 승인과 철회 사항을 대조한다. 외장 파일을 가지고 있는 것만으로 실행 권한이 생기지 않는다.
