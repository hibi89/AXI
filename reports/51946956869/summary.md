# Pocket 표 조회와 AXNODE 읽기 전용 검사

[기준](../../docs/POCKET_AXNODE_V1.md) · [시험 코드](../../ci/pocket.py) · [실패](https://github.com/hibi89/AXI/actions/runs/51946731673) · [재검사](https://github.com/hibi89/AXI/actions/runs/51946956869) · [결과](results.json)

3c7ee2b75302a08e6c2d90e122ff049df8d3ce2c에서 Python 3.11로 python -I -B ci/pocket.py 실행. 최초 WebDriver의 완료 함수를 첫 인자에서 찾던 도중 추가한 파일과 혼동해 두 OS에서 시간이 초과됐다. 마지막 인자를 사용하도록 검사 도구를 수정했다. 동일한 제품 HTML로 다시 검사했다.

- Ubuntu 24.04, Windows 2022에서 Node.js와 AXI-0cb76c4.zip의 32개 표 조회 결과가 모두 일치했다.
- AXNODE 25개씩의 목차·전체 검사 50건이 일치했다. 허용은 목차 5건, 전체 4건이다. 본문 한 바이트 변경은 전체 검사에서 감지됐다. 64개 섹터 파일의 요청 수는 목차 2회, 전체 66회였다.
- Chrome 158과 159에서 화면 너비 320·390·768·1280으로 표, 재확인, 긴 값, 초기화, 정상과 손상 파일의 실제 표시를 확인했다. LF로 통일한 HTML의 SHA-256은 913e8fa1c53910a96512bd1569043f2373cbaad693eb102a9ee0d8e5713db580이다.

실행 권한, 모바일 OS, 물리 USB, 모델 추론은 평가하지 않았다. [Windows 설치 검사](https://github.com/hibi89/AXI/actions/runs/51946956835)는 별도 오류로 미통과다.
