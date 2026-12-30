# AXZ-P55 · 작은 섹터 하나만 유지한 전체 검증

두 OS에서 각 8·32MiB 부가 자료의 최대 파이썬 할당량 중앙값이 기존 대비 약 94%와 98% 감소했다. 32MiB에서 약 33.02MiB→0.52MiB였다. 작은 패키지에서는 오히려 할당량이 증가했다. 두 경로 모두 모든 바이트를 읽고 부가 섹터 손상을 거절했다. 실제 운영 파일, VRAM 절감이나 전체 프로세스 최고 메모리로 해석하지 않는다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52716663949) · [측정값](observations.json) · ae3d5939beaa83a1f61991c52ba6fcfb01bbf19d
