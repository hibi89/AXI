# 같은 승인으로 네 프로세스가 동시에 재접수한 결과

[시험 기준](../../docs/PROCESS_RETRY_V1.md) · [실행](https://github.com/hibi89/AXI/actions/runs/51940676325) · [측정값](results.json)

커밋 6d08d06a763dfe85b78a4a1f82ca042cf329ce21, [AXI-1588002.zip](../../packaging/AXI-1588002.zip) SHA-256 446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88. Python 3.11에서 python -I -B ci/process_retry.py 실행.

|환경|작업공간|요청|신규|기존 반환|중복 생성|감사 오류|
|---|---:|---:|---:|---:|---:|---:|
|[compare (windows-2022)](https://github.com/hibi89/AXI/actions/runs/51940676325/job/160590273198)|30|240|30|210|0|0|
|[compare (ubuntu-24.04)](https://github.com/hibi89/AXI/actions/runs/51940676325/job/160590273472)|30|240|30|210|0|0|

기존 [한 프로세스 안의 스레드 경합](../51940090233/summary.md)과 별도의 시험이다. 매번 원본이 보존되고 새 작업 한 건이 모델 요청 없이 완료됐다. 이번 관측에서 프로세스 간 실패는 없었다. 프로세스 안의 잠금이 서로 다른 프로세스까지 잠근다는 뜻은 아니다.
