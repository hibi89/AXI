# AXZ-P13 · 한글 정산 함수의 수정 전후 재실행

Windows와 Ubuntu 각각 128건 중 64건에서 수정 전 오답을 재현했고 수정 후 128건이 모두 일치했다. 예를 들어 다른 업체가 같은 증빙 번호에 32840과 -32840을 기록한 사례가 보류에서 정상 합계 0, 3건으로 바뀌었다. 실행한 소스는 명시한 고정 전후 프로그램과 일치한다. 같은 한 함수와 데이터 변형을 사용한 시험이다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52709115027) · [측정값](observations.json) · cbf64ee69113752c9e05b24947f2a9afb9637826
