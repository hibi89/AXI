# S18·S20 · 오프라인 연구 자료의 적용 조건과 변경 검토

2026-12-26 16:11 KST · [사전 기준](../../docs/offline/research-scope-v2.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-9931538.zip)

[소스](https://github.com/hibi89/AXI/actions/runs/51912928035) 99315384c2cb255b3b440ecd9cdc605f155d1314 · [ZIP 검증](https://github.com/hibi89/AXI/actions/runs/51913192954) 8d2cf00cd62e2cbac4e7bf27bc9638b126c3c296

ubuntu-24.04 309건 통과·32건 생략, windows-2022 340건 통과·1건 생략. ZIP SHA-256은 b8e483cae9a1f5acf276abe5c9fa927511f3e20153a5b00d1f16857cf688238d이다. 기존 337개 시험을 유지하고 4개를 추가했다.

|사례|v1|v2의 제안 또는 사유|
|---|---|---|
|environment|HOLD|REVIEW_CHANGE|
|version|HOLD|REVIEW_CHANGE|
|subject|OK|REVIEW_CHANGE|
|only_other|OK|no_applicable_source|
|empty|REJECT|no_applicable_source|
|expired_other|HOLD|REVIEW_CHANGE|
|expired_target|HOLD|expired_source|
|all_expired|HOLD|expired_source|
|last_day|OK|REVIEW_CHANGE|
|agreement|OK|REVIEW_CHANGE|
|keep|OK|KEEP|
|conflict|HOLD|conflicting_values|
|fragment|REJECT|REJECT|
|bad_date|REJECT|REJECT|
|invalid_source|REJECT|REJECT|
|blank_version|OK|REJECT|
|missing_version|OK|REJECT|

## 해석

기존 v1은 주제별로 모든 유효 자료를 모아 서로 다른 값이 있는지 확인한다. v2는 지정된 대상 버전과 환경, 주제가 모두 일치하는 자료만 판정에 사용한다. 두 방식은 계약이 다르다. 비교할 때 v1 입력에서는 v2의 추가 필드를 제거했다. v1의 OK는 값의 일치 여부에 관한 결과이므로 변경 승인을 의미하지 않는다.

- environment와 version에서 두 자료의 값은 16과 32다. v1은 상충으로 보류했다. v2는 적용할 수 없는 자료 한 건을 제외하고 현행 값 8과 다른 16을 검토 후보로 제시했다. only_other에서는 일치하는 자료가 없어 제안을 보류했다.
- expired_other와 expired_target은 만료 자료의 적용 환경만 다르다. 전자에서 제외한 자료가 후자에서는 보류 사유가 됐다. 마지막 유효일은 포함했다.
- REJECT는 잘못된 입력을 뜻한다. 실행은 FAILED로 기록되고 결과 파일이 없다. HOLD는 자료가 부족하거나 만료 또는 상충한다는 판정이며 이유와 근거를 파일로 남겼다. 별도 시험에서 만료와 상충을 함께 기록했다.
- 자료 순서를 뒤집을 때 내용 판정과 정렬된 근거는 같고 입력 확인값은 달랐다. 순서까지 포함한 case와 결과 파일을 각각 확인한다.

## 재현

[소스 시험](../../tests/test_research_scope.py)은 사례마다 새 작업공간에서 작업을 접수하고 자동 실행한 뒤 원장과 파일을 대조한다. [ZIP 시험](../../tests/test_scope_bundle.py)은 소켓과 자식 프로세스 실행을 차단한 새 CLI 프로세스 12개로 변경 검토, 현행 유지, 상충 보류, 필드 누락 실패를 확인했다. 자료 원본과 초기 설정은 변경하지 않았다. [패키지 사용법](../../packaging/OFFLINE.md)과 [합성 예제](../../fixtures/research.evidence.v2.json)를 참고한다.

    python -I -m unittest discover -s tests -p test_research_scope.py -v
    python -I -m unittest discover -s tests -p test_scope_bundle.py -v

공개 합성 자료의 규칙 검증이다. 모델 호출은 없으며 자료의 실제 진위, 미지 문제의 정답률이나 제안한 설정의 성능은 측정하지 않았다. 버전과 환경은 문자열로 정확히 비교한다. 온라인 최신성은 미확인이다.
