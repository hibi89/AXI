# 준비한 실행 환경을 Windows의 다른 폴더로 옮기기

[생성 계획](../../docs/offline/portable-folder-v1.md) · [대조 계획](../../docs/offline/portable-verify-v1.md) · [사용법](../../docs/offline/PORTABLE.md) · [실측값](results.json)

커밋 81d77dbcaefef66d6a40830451d6c45d7f36408d에서 Python 3.11로 python -I -m unittest discover -s tests -v 실행. 각 단계에 앞 단계의 기존 검사 이름이 포함됐다. Ubuntu에서는 Windows 전용 시험을 생략했다.

|커밋|실행기|통과|실패|생략|초|
|---|---|---:|---:|---:|---:|
|[e85e6c3f5](https://github.com/hibi89/AXI/actions/runs/51931049907/job/160559922222)|ubuntu-24.04|370|0|45|157.165|
|[e85e6c3f5](https://github.com/hibi89/AXI/actions/runs/51931049907/job/160559922512)|windows-2022|414|0|1|498.495|
|[81d77dbca](https://github.com/hibi89/AXI/actions/runs/51931241537/job/160560525002)|windows-2022|415|0|1|412.159|
|[81d77dbca](https://github.com/hibi89/AXI/actions/runs/51931241537/job/160560525168)|ubuntu-24.04|370|0|46|175.69|

## 이동 결과

- [생성 도구](../../packaging/portable.py)가 Windows CPython 3.11.9과 프로그램 파일 1642개, 총 36813798바이트를 기록했다. 목록 자체와 사용자 작업 자료는 이 수치에서 제외했다.
- 목록 SHA-256은 4a7d8fed891df11891428af242c04488fbca3ffdcb4a33ba2f203c7d56486ba4이다. 실험 설치본에 한정된 값이다. 자체 생성한 폴더는 그 폴더의 확인값을 사용해야 한다.
- 앱 ZIP SHA-256은 2acf86985eb48f37f3d03db63c16941579d4fba3c19ff2a7e4a4879bfce3bf3d이다. [기본 ZIP](../../packaging/AXI-daffce3.zip)과 동일하다. 실행기 런타임과 생성된 휴대 폴더는 저장소에 올리지 않았다.
- [이동 시험](../../tests/test_portable_folder.py)은 생성 위치를 한글과 공백이 있는 경로로 변경하고 PATH를 System32로 제한했다. 기존 Python 위치 설정은 비어 있는 옛 경로를 가리켰다. Check.cmd와 감사 훅을 건 별도 실행에서 모델 없이 정산·충돌·검토·검색·무관한 질문 보류를 통과했다.
- SQLite와 Tk 창을 열고 Tcl과 Tk 경로 및 파일 위치를 가진 로드 모듈 158개의 위치를 확인했다. 감사 훅은 별도 Python 시험의 소켓과 하위 프로세스 실행을 차단했다. Windows 자체의 망 단절 증거는 아니다.

## 시작 전에 확인

[검사 도구](../../packaging/verify-portable.ps1)는 별도로 받은 확인값, 목록, 파일을 대조했다. 실제 폴더에서 Python 생성 도구와 PowerShell의 개수 및 확인값이 일치했다. [합성 폴더](../../tests/test_portable_powershell.py)에서 잘못된 확인값, 목록 변경, 빈 목록, 파일 누락·손상·추가, 루트 및 내부의 연결 폴더를 모두 거절했다. 기존 .axi 작업 내용은 무결성 검사에서 제외한다. 이동 시험의 Python 검사에서도 앱 손상, 목록 변경, 파일 추가, 설정 파일 누락을 거절했다.



호스트에는 Python이 설치돼 있다. 깨끗한 별도 PC, 일반 사용자 권한, 물리 USB 분리, 전원 중단, 실제 로컬 모델, 그래픽카드 성능 등은 검증하지 않았다.
