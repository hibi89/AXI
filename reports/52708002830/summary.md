# AXZ-P08 · 기존 합성 복구의 편집 손실 재현

Windows와 Ubuntu의 일회용 폴더 각각에서 기존 방식은 시작 전 편집 2건을 보류했지만 쓰기 직전 주입한 편집 2건을 덮어쓰고 복구 완료로 처리했다. 별도 사본은 편집 4건을 모두 보존하고 보류했다. 무편집 대조군에서는 원래 방식이 원위치 복구했고 별도 방식은 복원본만 생성했다. 기존 MVP는 고정 합성 사본에서만 사용한다. 사용자 원본에 이 절차를 적용하지 않는다.

[Actions](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/52708002830) · [측정값](observations.json) · 74919afed034662548ec20b0f6df717db190790a
