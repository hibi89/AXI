# AXZ-P122 · APP06 고정 합성 프로그램의 Linux 격리

Ubuntu Python 3.11.18에서 Landlock ABI 8과 seccomp를 적용했다. 상위 읽기와 사본 쓰기 및 소켓 생성을 거부하고 시간·취소·출력·메모리 대조 후 매번 다음 정상 검사를 통과했다. A와 B 원본 모두 OK 8/1, 한 바이트 변경본 거부. Windows는 Linux 격리 도구가 없어 NOT_RUN이다. 일반 미신뢰 프로그램의 안전성이나 수정 후 회귀 통과를 의미하지 않는다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52744201408) · [측정값](observations.json) · 8b3e5bed30f36cdbd70505f5b24c2e74ce3c2a04
