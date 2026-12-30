# AXZ-P100 · 기존 제품 회귀에서 Windows 시간 초과

두 OS의 기존 MVP ZIP이 같은 지문으로 재빌드되고 실행됐다. Linux 기존 테스트 519개 중 77개 건너뜀, 442개 통과다. Windows 기존 단위 시험 전체는 685초 제한을 넘겨 실패했다. 부분 통과 수를 추정하지 않는다. 관측값의 missed는 이 회차에서는 프로세스 실패 유무다. Windows는 P104에서 분할 확인한다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52732100654) · [측정값](observations.json) · e407e3aaec208c61e95b6e52bc4ac75ab1bf2634
