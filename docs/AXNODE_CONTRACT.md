# AXNODE integration & experience package contract v1.0
## 1. 원형 호환
원본: [AXNODE FINAL_BLUEPRINT](https://github.com/hibi89/Freelancer/blob/fa30a28aa61c166b519ddb2663c3620537767f4e/docs/FINAL_BLUEPRINT.md). 사용자 선택 A안(독자 바이너리 및 섹터 주소표)을 유지. 기존 POC 기준은 little endian 64-byte header `<8sHHIQQ32s`, magic AXNODE1 NUL, count/index offset/index size/index SHA256; index entry `<16sBBHQQ32sH` + UTF-8 name. CONTROL(1), INSTRUCTION(2), RESOURCE(3), control 1개. 원본 POC opcode LOAD_CSV/SUMMARIZE/WRITE_REPORT만 실증 기록. AXI가 확장 opcode나 flags를 임의 배정하거나 원본 구현의 기능을 주장하지 않는다.
## 2. AXI 프로필(설계)
AXI experience manifest는 원본 규격이 허용하는 payload 또는 sidecar `*.axnode.axi.json`에 저장. 양 파일 digest를 registry에 고정. 기존 parser가 알 수 없는 필수 기능은 fail-closed; 호환성이 확인되기 전 AXI 신규 기능을 AXNODE 원본 지원으로 표시 금지.
- control: entrypoint, steps, dependency list, typed inputs/outputs, conditional branches, branch-selected join mode, loop bound, timeout, effect class.
- instruction: fixed opcode/function ID + args mapping (literal/schema-checked variables). 기존 실제 지원 opcode와 AXI adapter whitelist를 분리.
- resource: inline blob OR immutable local path reference, expected digest, max size, type, resource ID; 승인된 원격 resource는 후속 확장 별개.
- metadata sidecar: experience/version/family/applies_if/excludes_if, evaluator and receipt hashes, score/measurements, owner approval, revocation.
- signature/identity: trust registry와 별도 승인, 미서명·낯선 패키지는 inspect만, production trust는 검증된 publisher/signature를 별도 구현.
## 3. 예시 (논리적 manifest, 바이너리 파일 아님)
```json
{
 "experience_id":"backend-docs-v1","version":1,
 "applies_if":{"family":"backend","language":"python","change":"docstring"},
 "excludes_if":["generated-code","unapproved-write"],
 "steps":[
  {"id":"scan","op":"python_ast_scan","deps":[],"effect":"read"},
  {"id":"draft","op":"docstring_diff","deps":["scan"],"effect":"scratch-write"},
  {"id":"test","op":"approved_test_adapter","deps":["draft"],"effect":"scratch-exec"},
  {"id":"join","op":"assemble_report","deps":["draft","test"],"effect":"read"}
 ],
 "limits":{"timeout_s":300,"max_parallel":1},
 "outputs":["patch","test_receipt","review_report"]
}
```
이 op들은 AXI 목표 adapter 예시이며 기존 AXNODE POC opcode로 주장하지 않는다.
## 4. 선택/지연 로드/스케줄
1. 파일 open은 inspect/parse만. bounds, header, index, digest, unique IDs, unknown mandatory flags, path traversal, overlapping ranges, graph cycles/unreachable nodes, type constraints 검증.
2. run을 별도로 요청하면 manifest, capability, owner approval, environment compatibility, budget preflight; 실제 로딩 전 실행 가능성 확인.
3. topological ready queue: 제어 그래프상 필요한 sector만 load/verify; 분기는 명시 조건, join은 선정된 선행 노드의 typed 결과를 기다림. 기본 직렬. 각 step 후 불필요 자원 해제, 큰 내용은 stream 또는 disk spool.
4. 외부 참조는 코드 원본을 직접 자동 실행하는 기능이 아니다. local approved tool/asset registry에서 ID+digest를 match하고 타입을 확인한 뒤 실행. 원격 download/execute는 기본 OFF.
5. 지속 실행: durable states PENDING/READY/RUNNING/VERIFIED/FAILED/HOLD/SKIPPED, pause/timeout/cancel, checkpointer와 receipts. 입력/계획 digest 및 권한 변화 시 기존 checkpoint 무효·재확인. 중간 결과를 disk spool에 저장, 필요한 시점에 다시 호출, 불완전 join 금지.
6. 출력은 deterministic result merger/explicit conflict policy를 사용하여 typed schema 검사, 최종 검수. 모델 기반 취합은 별도 비용 및 채점 대상.
## 5. 안전한 경량화와 보존
저장 용량과 실행 메모리는 별개의 지표. 3GB 본체를 참고하는 1KB AXNODE가 본체의 3GB를 제거하지는 않는다. 외부 참조가 없거나 digest가 다르면 HOLD. SHA256은 무결성 확인용, 게시자 신뢰는 별도. 기본 파일 64MiB/sector 64개/resource 10MiB 등 POC 제한을 일단 유지하고 측정으로 상향 여부 검토; 압축 지원 없음 기본, 도입 시 출력 제한. 대형 자원은 stream, 독립 artifact 경계, quota.
## 6. acceptance
Golden POC 호환 fixture 실제 확보 또는 재현 후 exact hash; pack→inspect→validate→run→result; corrupt index/payload, duplicate, unknown mandatory, overlaps, traversal, oversize, invalid DAG, type mismatch, stale external ref, unauthorized execute, pause/resume, idempotent retry, missing branch, incomplete join; 각 실패는 명시 오류와 zero unauthorized effects. 실제 원본 AXNODE 런타임 호환성 NOT_RUN.

## 7. AXI v1.1 검색·결합 계약

새 바이너리 타입을 할당하지 않는다. AXI 레지스트리와 별도 메타데이터에서 다음 정보를 관리한다.

| 레코드 | 필수 정보 |
|---|---|
| NodeVersion | node_id, version, display_name, aliases, binary_digest, manifest_digest, ports, predicates, effects, evaluator_refs |
| DataVersion | asset_id, version, digest, local_resolver_id, schema, source, observed_at, review_at, usage_scope |
| Dependency | parent_version, step_id, child_version 또는 asset_version, required_ports, condition, join_policy |
| RunLock | run_id, root_version, resolved_refs, input_digest, policy_version, evaluator_version, environment, model_if_used |
| Evaluation | subject_version, suite_digest, checker_version, score_by_check, critical_failures, cost, evidence, assessed_at |
| Promotion | old_version, new_version, reason, evidence_refs, authorized_by, timestamp, rollback_target |

실행 시에는 latest와 같은 이동 참조를 허용하지 않는다. 별칭은 검색에만 쓴다. 내부 참조는 ID와 버전으로 해결한 뒤 다이제스트를 확인한다. 데이터 본문·사용자 원본·인증 정보는 메타데이터에서 제외한다. 참조가 없거나 다른 파일로 바뀌었으면 해당 경로를 HOLD한다.

예시로 백엔드.axnode의 영구 ID는 backend이고, 정산 규칙은 settlement-rules의 특정 버전으로 고정한다. 새 버전은 따로 등록한다. 이전 실행을 재개할 때 새 규칙으로 조용히 바뀌면 실패다. 하위 검수 노드도 같은 규칙을 적용하며, 노드 파일에 적힌 점수는 검증 저장소의 증거와 대조하기 전에는 신뢰하지 않는다.
