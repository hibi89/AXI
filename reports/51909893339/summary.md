# S09·S12·S13·S14·S16·S20 · 연결된 계산의 재사용 범위

2026-12-26 15:41 KST · [사전 기준](../../docs/offline/pipeline-activation-v1.md) · [코드](../../tests/test_pipeline.py) · [측정값](samples.json) · [Actions](https://github.com/hibi89/AXI/actions/runs/51909893339)

시험 커밋 11f381fe48cb64a3e4e30138ff11d2237553104e. windows-2022 328건 통과·1건 생략, ubuntu-24.04 298건 통과·31건 생략. [이전 시험](../51909726018/summary.md)의 ZIP과 같은 SHA-256을 확인했다. 추가한 세 시험은 소스에서 실행했다.

승인 교체 후 원래 버전으로 복귀한 노드와 그 결과에 의존하는 단계만 다시 계산했다. 세 경우 모두 최종 값은 38이고 모델 호출은 0건이었다. 결과 저장 직전과 강제 종료 후 재개 시에도 변경된 승인으로 작업을 이어가지 않았다.

|승인 교체 후 복귀|재사용|다시 계산|
|---|---|---|
goods | fee | goods, finish
fee | goods | fee, finish
finish | fee, goods | finish

goods는 상품 합계 30, fee는 배송비 8, finish는 합계 38이다. 각 조건에서 한 번 더 실행하면 세 단계 모두 재사용했다.

최종 합산 직후 승인이 바뀌면 approval_changed, 첫 단계 저장 후 프로세스 종료와 배송비 승인 변경을 거치면 pipeline_checkpoint_scope_changed로 보류했다. 두 경우 모두 출력 파일과 해당 작업의 진행 기록 및 재사용 값이 없음을 확인했다. 새 접수에서는 각각 선행 단계 둘과 상품 합계만 재사용했다. 기존 동작이 기준을 충족해 계산 엔진은 수정하지 않았다.

    python -I -m unittest discover -s tests -p test_pipeline.py -v
