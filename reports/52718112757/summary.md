# AXZ-P61 · 실제 모델 생성 확인

Ubuntu CPU에서 Qwen3-0.6B-Q8_0과 llama.cpp b6500을 고정해 임시 환경의 루프백에서 생성했다. 서버 기동 후 준비까지 517ms였다. 숫자만 답하도록 한 두 요청에서 영어 한 건은 일치했고 한국어 한 건은 출력 4토큰 내 정확히 일치하지 않았다. 응답 내용은 보관하지 않아 원인을 언어 또는 출력 길이로 단정하지 않는다. Windows 실모델과 GPU는 미실행했다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52718112757) · [측정값](observations.json) · d7ae0c40871c6cb402d986bdf0521f2b98174f44
