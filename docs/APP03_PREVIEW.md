# APP03 · 파일 적용 판정과 읽기 전용 계획 v1

[회귀 기록](../reports/52134748269/summary.md) · [작업표](backlog/APP.md#app03) · [명세](../src/axi/task.py)

## 현재 호출 경로

|작업|CLI|작업대|공유하는 처리|
|---|---|---|---|
|후보 목록|experience discover|ExperienceManager의 검색창|[registry](../src/axi/registry.py)의 discover와 search가 공통 검색을 사용한다. 결과는 실행 권한이 없다.|
|명세 사전 비교|experience assess|선택 버전의 명세 대조|registry.assess가 활성 버전과 본문 해시, 환경, 출력, 자료를 확인한다.|
|파일 사전 검사|node preflight|Desk.node_preflight|[node.preflight](../src/axi/node.py)는 파일 쌍과 로컬 승인을 읽는다. 이 검사만으로 작업에 맞는 키인지 판단할 수 없다.|
|자동 계산|run ID --auto|Desk.run의 자동 선택|[automatic](../src/axi/__main__.py) → storage.execute → 정산 L1 또는 승인된 계산식 탐색. 정산은 지정 파일을 사용하지 않는다.|
|파일 실행|node run FILE ID|[Desk.node_run](../src/axi/ui.py)|node.operate → 파일과 메타데이터 검사 → [execute_package와 _claimed](../src/axi/storage.py) → 신규 작업 PRECHECK → 실행 직전 활성화 대조 → run_graph 또는 transform.run → 결과 확정|
|복구|node run FILE ID --resume|Desk.node_run의 복구 선택|기존 package 잠금·활성화 번호를 유지한다. 새 실행의 거절 영수증을 기존 작업에 덮어쓰지 않는다.|

## 판정 순서

1. 신규 파일 실행에서 먼저 봉투와 각 섹터, 메타데이터, 바이트 해시를 확인한다. 로컬 레지스트리의 선언 버전으로 다시 내보낸 쌍과 대조한다. 손상과 반대 키가 동시에 있으면 손상을 먼저 보고한다.
2. 정상 쌍의 승인과 작업 종류, 원래 환경·출력, 정산 키 또는 계산식 계약을 대조한다. 정산 환경만 바뀐 경우 기존 규약에 따라 이전 환경의 값을 제외하고 재계산한다.
3. 거절하면 QUEUED → PRECHECK → HOLD 또는 FAILED만 기록한다. 결과와 실행 폴더를 만들지 않는다. 승인된 작업의 실행·확정 시 기존 재검사도 유지한다.
4. 계산 후 금액 충돌은 검수 가능한 결과가 있는 HOLD다. 임의 ValueError는 적용 보류로 분류하지 않는다. 예외 처리는 파일 검증 경계에서 정한 오류에만 적용한다.

## 계획 형식 고정 · 아직 공통 UI에 연결하지 않음

다음은 계약 예시다. 실제 수치와 해시는 요청에서 계산하며 예시 ID에 실행 권한이 없다.

```json
{
  "schema": "axi.preview.v1",
  "requirement_ids": ["R1"],
  "task_digest": null,
  "requested_mode": "file",
  "candidates": [
    {"node": "settlement.receipt", "version": 1, "body_digest": null,
     "activation": null, "eligible": false, "reason": "settlement_identity_mismatch"}
  ],
  "decision": "HOLD",
  "selected": null,
  "allowed_effects": [],
  "remaining_budget": 2,
  "execution": "NOT_RUN",
  "model_calls": 0
}
```

- requested_mode는 auto 또는 file이다. decision은 CHOOSE·READY·HOLD·FAILED 중 하나다. 모호한 후보는 CHOOSE로 남긴다. READY의 selected에는 선택한 경로와 해당하는 고정 참조가 있어야 한다. 신규 결정적 경로에 가짜 노드 ID를 만들지 않는다.
- task_digest는 실제 요청의 compact 정렬 JSON 해시다. 후보 본문·파일·ZIP 해시는 서로 대체할 수 없다. 미측정 값은 null이다. 활성 버전 확인이 필요한데 근거가 누락되면 READY가 될 수 없다.
- allowed_effects는 승인과 계획이 공통으로 허용한 대상만 담는다. 남은 예산은 명세 상한에서 확정 사용량을 뺀 값이다. 미리보기는 원장 쓰기·작업 접수·승격·생성 호출을 하지 않는다.
- 실행 시 사용자가 제출한 미리보기 내용을 신뢰하지 않고 원본 명세와 현재 승인에서 다시 계산한다. 계약 변경 시 새 버전을 사용한다. APP03-03부터 동명 후보, 미리보기 무효화, CLI·UI의 공통 출력과 재개를 확인한다.
