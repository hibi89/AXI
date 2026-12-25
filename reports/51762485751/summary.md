# Backend40 공개 기능 검증

[과제·정답 고정 dc08015](https://github.com/hibi89/AXI/commit/dc0801549fe24385c4fd789ee21127d9a48bd0e0) · [실행 51762485751](https://github.com/hibi89/AXI/actions/runs/51762485751) · 소스 506c206d6633320ea8cbd6c027a1719bf0913266

40개 독립적인 JSON 변환 계약을 개발 20개, 검증 10개, 공개 회귀 10개로 나누었다. 기준식으로 한 번에 95개 입출력을 검사했다. 3회 반복에서 각 OS의 120개 실행과 285개 검사 모두 통과했다. 각 과제의 모든 입력에서 JSON 자료형과 값이 일치해야 성공으로 기록했다. 사용자 원본·비공개 자료는 사용하지 않았다.

| 환경 | 과제 단위 중앙값 | 평가 프로세스 CPU 시간 합계 | 과제별 Python 할당 최대치 |
|---|---:|---:|---:|
| Linux | 0.442 ms | 59.006 ms | 44,226 bytes |
| Windows | 0.662 ms | 78.125 ms | 43,218 bytes |

Python 할당량은 tracemalloc으로 과제 내부만 측정했다. 프로세스 전체 RAM 및 모델의 메모리는 미측정이다. 시간에는 표현식 해석, 정답 대조와 추적 비용이 포함된다. 각 OS의 성능을 비교하기 위한 동일 사양 시험은 아니다.

실행 명령은 `python -I -m axi bench run --suite backend40 --arm B0 --mode deterministic --source 506c206d6633320ea8cbd6c027a1719bf0913266`이다. 이 모드의 arm은 null이다. 실제 모델 B0·B1은 NOT_RUN이다. 모의 응답 시험은 첫 실패 후 재시도와 시험값 비노출을 확인했다. 모의 시간 초과 40개는 B1 호출 80건 후 분모 40개에 모두 실패로 남는다. 실제 모델이 지정되지 않으면 호출 수는 null이다.

아래 집계는 Linux와 Windows 출력 순이다. 입력값과 정답은 모델 프롬프트에서 분리했지만 과제와 정답 파일은 공개돼 있다. 비공개 미지 평가, 독립 감사, 임의 프로그램 개발, 전체 분야 점수는 이 결과로 판정하지 않는다.

```json
[
  {
    "run_id": "9d16e2dbb01448ec806878d8f57680b2",
    "mode": "deterministic",
    "arm": null,
    "denominator": 120,
    "counts": {
      "PASS": 120,
      "FAILED": 0,
      "NOT_RUN": 0
    },
    "probes": 285,
    "passed_probes": 285,
    "median_ns": 442006.5,
    "total_cpu_ns": 59006223,
    "max_python_peak_bytes": 44226,
    "model_calls": 0,
    "domain_score": null,
    "results_hash": "6ad99dd76b105c34c7e126056b312e8eb27bd19aab9f1a94bd6265c44f10fb23",
    "ended": {
      "utc": "2026-12-25T09:24:17.228668+00:00",
      "kst": "2026-12-25T18:24:17.228668+09:00"
    }
  },
  {
    "run_id": "fccda3c76f534f5ea8b0cf2396ee27a5",
    "mode": "deterministic",
    "arm": null,
    "denominator": 120,
    "counts": {
      "PASS": 120,
      "FAILED": 0,
      "NOT_RUN": 0
    },
    "probes": 285,
    "passed_probes": 285,
    "median_ns": 662400,
    "total_cpu_ns": 78125000,
    "max_python_peak_bytes": 43218,
    "model_calls": 0,
    "domain_score": null,
    "results_hash": "d54d73b944bc0e0e2799f0b2f3521686b2b038d61fb29740ef1f330cd243cb11",
    "ended": {
      "utc": "2026-12-25T09:24:52.066262+00:00",
      "kst": "2026-12-25T18:24:52.066262+09:00"
    }
  }
]
```
