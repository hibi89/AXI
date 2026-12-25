# 정산 경로 비교 · CLOUD_CPU_SYNTHETIC

[실행 51759617537](https://github.com/hibi89/AXI/actions/runs/51759617537) · 소스 b9a93ea74c975831c257a48ce23f0e9fc450a374. 패키지 설치 후 `python -I -m unittest discover -s tests -p test_paired.py -v`로 재현한다.

시험은 입고 ID 단일 키 절차 하나를 직접 승격한 뒤 공개 합성 입력 40개를 각 경로에서 3회씩 평가했다. 순서 난수 시드는 42다. 입력 해시는 b3d1d8ea07419111445303cf9cdcb465a5c9e1f025c50d344babe35a3d01b01e. 판정 함수는 settlement-exact.v1이다. 모든 조건에서 모델 호출은 0회다. B0–B2는 이 모드에서 동일한 규칙 계산으로 귀결된다. B3–B5는 각각 90건만 단일 키 경험을 사용했다. 나머지 30건은 거래처 복합 키로 바뀌어 직접 계산했다. 각 운영체제에서 720건 중 정답 불일치와 실행 실패는 0건이었다.

| 120회 합계 (ms) | B0 규칙 | B1 규칙 | B2 규칙 | B3 절차 | B4 매번 포장·검사·그래프 | B5 합친 절차 |
|---|---:|---:|---:|---:|---:|---:|
| Linux | 28.092 | 28.287 | 28.059 | 22.041 | 37.340 | 22.301 |
| Windows | 33.034 | 32.716 | 32.138 | 26.038 | 38.904 | 24.461 |

이 조건에서 B4의 합계는 두 환경 모두 B3와 B5보다 길었다. B5와 B3는 이 입력 범위에서는 같은 합산 구현을 사용한다. 둘의 차이를 알고리즘 개선으로 해석할 수 없다. B4는 포장과 검증까지 측정해 순수 그래프 실행 비용을 따로 판별할 수 없다. 작은 정산에는 직접 경로를 유지하고, 후속 실험에서 미리 포장한 파일의 반복 실행 비용을 따로 측정한다.

호출 전 경험 생성·승격과 전체 저장소 조회, 결과 파일 쓰기 시간은 위 합계에서 제외됐다. 손익분기점, 실제 모델 비교, 메모리, 도메인 점수와 미지 과제 성능은 미측정이다. 원시 행은 임시 러너에서만 생성했다. 다음은 CI 출력에 보존된 집계다.

```json
[
  {
    "run_id": "8a35272b9a724d85a281bea189fb5b22",
    "mode": "deterministic",
    "status": "FINISHED",
    "model_arms": false,
    "results": {
      "B0": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 24776,
        "total_ns": 28091925,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B1": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 25387,
        "total_ns": 28287332,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B2": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 24997,
        "total_ns": 28059441,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B3": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 23199,
        "total_ns": 22040837,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B4": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 248069,
        "total_ns": 37339814,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B5": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 23338.5,
        "total_ns": 22300942,
        "prompt_tokens": 0,
        "eval_tokens": 0
      }
    },
    "active_nodes": 1,
    "ended": {
      "utc": "2026-12-25T09:02:15.641546+00:00",
      "kst": "2026-12-25T18:02:15.641546+09:00"
    },
    "break_even": null,
    "reason": "discovery costs not measured",
    "domain_score": null
  },
  {
    "run_id": "2f88518d07cd47d286510d3a569761ee",
    "mode": "deterministic",
    "status": "FINISHED",
    "model_arms": false,
    "results": {
      "B0": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 23650,
        "total_ns": 33034400,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B1": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 23550,
        "total_ns": 32715600,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B2": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 23850,
        "total_ns": 32137700,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B3": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 21600,
        "total_ns": 26038300,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B4": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 235150,
        "total_ns": 38904400,
        "prompt_tokens": 0,
        "eval_tokens": 0
      },
      "B5": {
        "n": 120,
        "passed": 120,
        "errors": 0,
        "calls": 0,
        "median_ns": 21250,
        "total_ns": 24460700,
        "prompt_tokens": 0,
        "eval_tokens": 0
      }
    },
    "active_nodes": 1,
    "ended": {
      "utc": "2026-12-25T09:02:21.502626+00:00",
      "kst": "2026-12-25T18:02:21.502626+09:00"
    },
    "break_even": null,
    "reason": "discovery costs not measured",
    "domain_score": null
  }
]
```
