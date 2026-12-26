# AXNODE 강제 종료와 복구 · 단기 시험

[설계와 첫 실패](../../docs/RECOVERY_CHAIN_V1.md) · [측정 코드](../../ci/recovery_chain.py) · [단기 원시값](smoke.json) · [실행 전체](https://github.com/hibi89/AXI/actions/runs/51951347549)

AXI-ebd2a12.zip을 사용했다. 첫 실행은 철회된 파일을 남겨 두고도 감사 결과가 CLEAN이기를 요구해 중단됐다. 같은 ZIP에 올바른 철회 경고를 요구하도록 고쳤다. Python 3.11에서 `python -I -B ci/recovery_chain.py`로 재현한다.

|환경|강제 종료|재개 후 완료 영수증|사본 복원|철회 후 감사|
|---|---|---|---|---|
|[smoke (ubuntu-24.04)](https://github.com/hibi89/AXI/actions/runs/51951347549/job/160623721629)|4곳|각 1개|4회|HOLD · revoked_dependency|
|[smoke (windows-2022)](https://github.com/hibi89/AXI/actions/runs/51951347549/job/160623722099)|4곳|각 1개|4회|HOLD · revoked_dependency|

각 구간은 EVALUATING에서 재개했고 철회 전 감사는 모두 CLEAN이었다. 출력 전에는 파일이 없었고 이후 세 지점에서는 이미 파일이 있었다. 중복 완료 없이 같은 작업을 복구했다. 실제 전원 손실, 물리 USB, 실제 모델과 운영체제 망 분리는 시험하지 않았다.

[Windows 60분 실행](https://github.com/hibi89/AXI/actions/runs/51951347549/job/160623877135)은 별도 작업이다. 위 집계에는 포함하지 않았다. 이 보고서를 작성할 때 실행 중이었다.

## 후속 확인

[60분 장기 시험과 원시 측정 행](endurance.md)을 별도 기록했다. 네 차례 복원과 64주기를 통과했다.
