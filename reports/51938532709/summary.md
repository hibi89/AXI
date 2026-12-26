# 마지막 소스 검사 · Windows 동시 재접수 오류

2026-12-26 20:10 KST · [실행 51938532709](https://github.com/hibi89/AXI/actions/runs/51938532709) · [검사 수와 생략 목록](results.json) · [소스 a0525b2](https://github.com/hibi89/AXI/commit/a0525b25c32be0280d412744f761c3ac86dece79)

|실행기|전체|통과|오류|생략|
|---|---:|---:|---:|---:|
|[Windows Server 2022](https://github.com/hibi89/AXI/actions/runs/51938532709/job/160583535788)|444|442|1|1|
|[Ubuntu 24.04](https://github.com/hibi89/AXI/actions/runs/51938532709/job/160583535472)|444|389|0|55|

[반례 고정 검사](../../tests/test_rejected_lesson.py)에서 API는 두 환경, Tk는 Windows에서 2번 버전 승격 거부, 3번 격리, 4번 승격 후 50000 반환을 확인했다. 해당 소스의 전체 회귀는 실패했다. 최신 기능이 담긴 새 ZIP을 검증본으로 지정하지 않았다.

## 다음에 먼저 재현할 오류

[tests/test_retry_held.py 56행](https://github.com/hibi89/AXI/blob/a0525b25c32be0280d412744f761c3ac86dece79/tests/test_retry_held.py#L56)에서 같은 승인값으로 4개 스레드가 8회 재접수할 때 한 호출이 아래 경로에서 중단됐다.

```text
RetryHeld.test_serialized → retry_held (storage.py:322)
→ ledger (storage.py:170) → _store (storage.py:77)
→ require (task.py:28) → ValueError: unsafe database
```

[검사 위치](https://github.com/hibi89/AXI/blob/a0525b25c32be0280d412744f761c3ac86dece79/src/axi/storage.py#L70-L78)는 DB 본체와 -shm, -wal, -journal 파일의 일반 파일 여부, 링크 수, 재분석 속성을 확인한다. 어느 파일의 어떤 조건이 실패했는지 로그에 없다. DB 손상, 사용자 자료 손실, 이번 기능과의 인과관계 모두 확인되지 않았다.

### 재개 후 검사 순서

1. 동일 소스의 별도 Windows 클라우드 환경과 합성 작업공간에서 Python 3.11로 실행한다. 다음은 재현용 명령이며 이번 정리 작업에서 재실행하지 않았다.

```powershell
python -m pip install --no-deps .
python -I -m unittest discover -s tests -p test_retry_held.py -k test_serialized -v
python -I -m unittest discover -s tests -v
```

2. 실패 시 파일 종류, 상대 접미사, 링크 수, 속성, 스레드별 처리 순서만 관측한다. 경로 원문이나 DB 내용을 수집하지 않는다. 단일 요청과 4개 스레드를 대조하고 발생 횟수와 분모를 남긴다.
3. 확인된 원인만 수정한다. 일반 파일·단일 링크·재분석 지점 거부 검사를 약화하지 않는다. 단순 오류 무시나 통과할 때까지의 재시도로 종결하지 않는다.
4. 같은 시험에서 QUEUED 1건, EXISTING 7건, 자식 ID 1개를 요구한다. 제안하는 확인량은 Windows 독립 작업공간 30회와 Ubuntu 대조다. 링크·잘못된 승인·권한 철회 거절도 함께 재검사한다. 최초 실패 로그를 유지하고 수정 전후 빈도를 기록한다.
5. 양쪽 전체 회귀와 새 ZIP 검증으로 넘어간다. [재개 계획](../../docs/NEXT_STEPS.md)에서 R2 이후를 따른다.
