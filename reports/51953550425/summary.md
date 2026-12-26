# 검증 ZIP에서 Windows 휴대 폴더 구성

2026-12-26 22:30 KST · [검증 ZIP](../../packaging/AXI-6ada893.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[6ada89372](https://github.com/hibi89/AXI/actions/runs/51953062127/job/160629059636)|ubuntu-24.04|433|76|190.943|
|[6ada89372](https://github.com/hibi89/AXI/actions/runs/51953062127/job/160629059885)|windows-2022|508|1|452.496|
|[1d0af8d63](https://github.com/hibi89/AXI/actions/runs/51953550425/job/160630571279)|windows-2022|510|1|550.192|
|[1d0af8d63](https://github.com/hibi89/AXI/actions/runs/51953550425/job/160630571581)|ubuntu-24.04|434|77|181.845|

[절차](../../packaging/OFFLINE.md) · [검사](../../tests/test_portable_archive.py) · [호스트 간 기준](../../docs/ARCHIVE_MOVE_V1.md) · [ZIP으로 준비](https://github.com/hibi89/AXI/actions/runs/51953662845) · [소스에서 준비](https://github.com/hibi89/AXI/actions/runs/51953662771)

개인용 준비 도구 portable.py와 별도 검사용 verify-portable.ps1을 ZIP에 넣었다. 발행자 신뢰와 ZIP 해시는 사용자가 실행 전에 대조해야 한다. 준비용 Windows PC에는 깨끗한 정식 Python 3.11과 Tk가 필요하다. 준비 이후 위치를 바꿔 시스템 Python 경로 없이 Check.cmd 및 Tk 작업대를 검사했다. 검사한 실행 폴더 1645개 파일과 로드한 모듈 158개를 확인했다. 출처 불일치, 해시 변경, 누락, 예상 밖 이름과 대소문자 충돌을 거부했다. 이동 후 HTML 한 바이트를 변경하면 PowerShell 검사가 중단됐다.

## 독립 Windows 작업 간 합성 이동

시험 소스 bcc710ddd59bb44a77e68ba57792db124e985fb2. Python 3.11.9 설치본을 호스트별로 사용했다. 프로그램 경로와 실험 입력을 분리했다.

|준비|단계|Windows 빌드|도구 기본 검사|수량 대조|수정 결과|
|---|---|---:|---:|---:|---:|
|소스|[send](https://github.com/hibi89/AXI/actions/runs/51953662771/job/160630919276)|20348|5|미실행|준비|
|소스|[receive](https://github.com/hibi89/AXI/actions/runs/51953662771/job/160631093592)|26100|5|미실행|50000|
|소스|[review](https://github.com/hibi89/AXI/actions/runs/51953662771/job/160631280409)|20348|5|미실행|50000|
|ZIP|[send](https://github.com/hibi89/AXI/actions/runs/51953662845/job/160630919604)|20348|5|13|준비|
|ZIP|[receive](https://github.com/hibi89/AXI/actions/runs/51953662845/job/160631099903)|26100|5|13|50000|
|ZIP|[review](https://github.com/hibi89/AXI/actions/runs/51953662845/job/160631326527)|20348|5|13|50000|

두 경로의 여섯 작업 모두 inventory 538a353dd674f589f472b04aac7fa3608be8ddf3296ecf96db6d48e28b4ac2b1가 일치했다. 원본과 다른 승인으로 복원하지 못했고 검증 파일의 변경과 누락을 거절했다. 첫 반례를 고정한 규칙은 오답이 재현돼 다시 격리됐다. 상한을 명시한 새 규칙은 50000을 반환했다. 별개 규칙의 경고도 마지막 작업에서 재현했다.

합성 스냅샷과 확인값을 작업 사이에서 전달했다. Windows 런타임 자체는 게시하거나 호스트 간 전달하지 않았다. USB 분리, 개인용 OS, 휴대폰, 실제 모델 및 재배포 권한을 확인한 결과는 아니다.
