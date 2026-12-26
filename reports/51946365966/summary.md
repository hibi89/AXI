# AXI Pocket과 PC 입력 대조

[시험 계획](../../docs/POCKET_V1.md) · [실행](https://github.com/hibi89/AXI/actions/runs/51946365966) · [세부 결과](results.json) · [시험 당시 HTML](https://github.com/hibi89/AXI/blob/73d1f7b8ba5886644a42b720ec8c9d872115b162/packaging/AXI-Pocket.html)

73d1f7b8ba5886644a42b720ec8c9d872115b162에서 Python 3.11로 python -I -B ci/pocket.py 실행. AXI-0cb76c4.zip과 HTML의 조회 함수를 비교했다. Ubuntu 24.04와 Windows Server 2022의 Node.js에서 합성 32건 모두 JSON이 일치했다. 값 12건과 보류 20건이다. 순서와 표 종류, 내용 변경도 감지했다. 같은 입력에 대한 브라우저와 CLI의 확인값은 개인정보의 암호화, 서명이나 작성자 확인 용도가 아니다.

파일을 실제로 열어 Chrome 158.0.8127.88 및 159.0.8154.59에서 화면 너비 320·390·768·1280을 점검했다. 긴 파일명·긴 값의 넘침, 텍스트 표시, 조회·재확인, 입력 변경, 초기화 중 기존 작업의 늦은 응답을 검사했다. 페이지의 리소스 요청 기록은 없었다. 두 체크아웃의 HTML 파일 해시는 다르고 합성 입력·기대 결과 해시는 같다. 배포본에는 줄 끝을 LF로 통일해 별도 대조한다.

실제 휴대폰 브라우저, 기기 파일 선택기, 물리적 외부망 차단은 아직 검증하지 않았다. 휴대기기 독립 추론도 검증하지 않았다.
