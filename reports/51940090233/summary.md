# Windows 재접수 경합 · 기존 검사 유지와 연결 종료 순서

[최초 실패](../51938532709/summary.md) · [시험 조건](../../docs/RETRY_RACE_V1.md) · [코드](../../ci/retry_study.py) · [관측값과 시간](results.json)

같은 승인으로 여덟 번 요청했다. 성공한 반복마다 QUEUED 한 건, EXISTING 일곱 건, 서로 같은 자식 ID와 최초 작업 보존을 확인했다. L2 실행의 모델 호출은 0회였다. 매회 별도 합성 작업공간을 만들었다.

|실행|환경|작업자 1명 실패/반복|작업자 4명 실패/반복|
|---|---|---:|---:|
|[d1dda649](https://github.com/hibi89/AXI/actions/runs/51939808376/job/160587540536)|compare (windows-2022)|0/30|1/30|
|[d1dda649](https://github.com/hibi89/AXI/actions/runs/51939808376/job/160587540796)|compare (ubuntu-24.04)|0/30|0/30|
|[2bda4647](https://github.com/hibi89/AXI/actions/runs/51939917807/job/160587894062)|compare (windows-2022)|0/30|3/90|
|[2bda4647](https://github.com/hibi89/AXI/actions/runs/51939917807/job/160587894473)|compare (ubuntu-24.04)|0/30|0/90|
|[15880023](https://github.com/hibi89/AXI/actions/runs/51940090233/job/160588443970)|compare (ubuntu-24.04)|0/30|0/90|
|[15880023](https://github.com/hibi89/AXI/actions/runs/51940090233/job/160588444419)|compare (windows-2022)|0/30|0/90|

첫 계측에서는 다른 코드에서 존재하지 않는 선택 파일을 확인하는 내용도 수집했고 앞 12개만 남겼다. 그 관측 개수를 오류 수로 사용하지 않는다. 다음 두 실행은 원장 열기 직전 검사에서 발생한 관측만 전부 기록했다. 명령은 python -I -B ci/retry_study.py 이며 수정본은 --require-clean으로 오류가 있으면 실패한다.

기존 Windows 동시 요청 실패 3회 중 2회는 store.sqlite-shm의 링크 수가 0인 순간 안전 거부가 발생했다. 나머지 한 번은 store.sqlite-wal 경로가 사라졌고 같은 반복에서 링크 수 0도 관측했다. 파일 교체 시점과 일치하는 정황이며 OS 내부의 삭제 주체까지 추적한 결과는 아니다.

[수정](https://github.com/hibi89/AXI/commit/15880023fbe570b1be35097f9de142ca78559d8a)은 같은 프로세스의 원장 쓰기와 읽기 전용 감사에서 파일 검사와 연결을 여는 구간을 연결 종료와 겹치지 않게 한다. 거래 전체에 잠금을 유지하지 않는다. 링크 수 0·다중 링크·디렉터리·재분석 지점은 계속 거부하고 오류 무시나 재시도는 넣지 않았다. [추가 회귀 검사](../../tests/test_ledger_boundary.py)는 네 경로 각각의 네 가지 잘못된 속성 및 독자가 열려 있는 중 쓰기를 검사한다.

이 결과는 관측한 두 운영체제와 한 프로세스 안의 시험에 한정한다. 여러 프로세스와 장기간의 재현 가능성은 별도다. 전체 제품과 패키지 판정은 개별 실행 결과를 따른다.
