# 추가 검증 사례의 저장 및 격리

2026-12-26 19:44 KST · [사전 실험](../51934784762/summary.md) · [실행 자료](results.json) · [ZIP](../../packaging/AXI-2529018.zip) · [사용법](../../packaging/OFFLINE.md)

SHA-256 efb3c1fae9ecffe99808e675782e548c8f65b8c38b21f2cc30bce8b9fa7e913d. Python 3.11에서 python -I -m unittest discover -s tests -v 로 전체 검사. 이전 [431개 검사](../51934682003/summary.md)를 이름으로 대조했다.

|커밋|실행기|통과|생략|초|
|---|---|---:|---:|---:|
|[252901859](https://github.com/hibi89/AXI/actions/runs/51934991203/job/160572398667)|windows-2022|432|1|401.049|
|[252901859](https://github.com/hibi89/AXI/actions/runs/51934991203/job/160572399008)|ubuntu-24.04|382|51|122.162|
|[2d38e6c7d](https://github.com/hibi89/AXI/actions/runs/51935390775/job/160573646911)|ubuntu-24.04|384|52|124.244|
|[2d38e6c7d](https://github.com/hibi89/AXI/actions/runs/51935390775/job/160573647129)|windows-2022|435|1|543.433|

[검사](../../tests/test_boundary_lesson.py)는 초안을 직접 만들고 저장된 검증 자료와 상태를 다시 읽는다. 기본 네 건과 다섯 건의 정답 일치는 검증 통과 상태로 두고 승격하지 않았다. 상한 50000을 알려 준 다섯 번째 예시의 불일치는 격리했다. 훈련용 입력, 중복과 형식 오류를 포함한 잘못된 아홉 건은 검증 파일을 쓰지 않았다. Windows Tk에서는 일부만 채운 경우, 승인 거부와 승인 중 변경 후 저장되지 않은 것을 확인했다. 같은 사례를 소스와 ZIP에서 다시 실행했다. Ubuntu에서는 Windows 화면 검사를 생략했다.

직접 아는 예외에 한정된다. 실제 업무 정답률·실제 모델 호출·GTX 1050 Ti 측정·물리 USB·독립 검수 근거로 쓰지 않는다.
