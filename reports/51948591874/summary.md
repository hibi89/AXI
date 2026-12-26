# Windows 설치 수정과 Pocket 및 상한 탐색 통합

2026-12-26 21:45 KST · [검증 ZIP](../../packaging/AXI-4872bbd.zip) · [검사 수와 생략 내역](results.json) · [실행 안내](../../packaging/OFFLINE.md)

SHA-256 865a3c17bb074e51cb4528315601aa58d8e6e13edd78c22aa86ec706e7068842. Python 3.11에서 python -I -m unittest discover -s tests -v 실행. 이전 버전의 검사 이름을 대조했다.

|버전|환경|통과|생략|초|
|---|---|---:|---:|---:|
|[4872bbda6](https://github.com/hibi89/AXI/actions/runs/51948098879/job/160613553263)|ubuntu-24.04|416|69|179.173|
|[4872bbda6](https://github.com/hibi89/AXI/actions/runs/51948098879/job/160613553567)|windows-2022|484|1|542.672|
|[87b39a2f8](https://github.com/hibi89/AXI/actions/runs/51948591874/job/160615112625)|ubuntu-24.04|417|70|133.357|
|[87b39a2f8](https://github.com/hibi89/AXI/actions/runs/51948591874/job/160615112846)|windows-2022|486|1|383.882|

[검사 코드](../../tests/test_install_pocket.py) · [PowerShell](../../packaging/operate.ps1) · [Pocket 파일 비교](../51946956869/summary.md) · [상한 탐색](../51948028864/summary.md) · [AXNODE 이동](../51945635837/summary.md)

## 원인과 재검증

- [첫 소스](https://github.com/hibi89/AXI/actions/runs/51946956835), [첫 ZIP](https://github.com/hibi89/AXI/actions/runs/51947434023), [다음 소스](https://github.com/hibi89/AXI/actions/runs/51947550527), [다음 ZIP](https://github.com/hibi89/AXI/actions/runs/51948015953)에서 Windows test_install이 Unexpected member로 실패했다. Ubuntu는 Windows 설치 검사를 생략한다. AXI-3c7ee2b.zip과 AXI-c47f5c1.zip은 실험 이력으로만 보존한다.
- 검증 스크립트가 새 AXI-Pocket.html 이름을 허용하지 않았다. 이 파일을 정확한 이름으로 허용하고 필수 항목과 확인값 형식을 점검했다. 실제 ZIP과 다시 빌드한 파일 모두에서 HTML 변경, 목록의 필수 이름 누락, 허용되지 않은 이름 추가와 잘못된 확인값 자료형을 설치 전에 거절했다.
- 한글·공백 경로에서 정상 설치·점검·제거, 기존 설치 검사의 반복 설치와 복귀·데모를 확인했다. 설치 프로그램은 실행용 pyz를 설치한다. Pocket은 압축 해제한 위치에서 따로 여는 단일 HTML이다. 원본 ZIP 해시 대조는 사용자가 별도로 해야 한다.
- 같은 ZIP에서 상한 추정 입력과 검증 분리, Windows 취소와 확인 중 변경, CLI 호출, Pocket 내부 파일의 LF 기준 해시도 확인했다.

Windows Server 2022의 임시 환경이다. Windows 11 개인 PC, 실제 USB 및 휴대폰, 로컬 모델의 정확도는 확인하지 않았다.
