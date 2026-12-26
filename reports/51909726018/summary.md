# S09·S12·S13·S14·S16·S20 · 실행 중 AXNODE 승인 교체 및 복귀

2026-12-26 15:41 KST · [사전 절차](../../docs/offline/activation-change-v1.md) · [측정값](samples.json) · [패키지](../../packaging/AXI-bd40bb7.zip)

[재현](https://github.com/hibi89/AXI/actions/runs/51908983445) 8f6f75b605be06d06d311647c375000694fe64fb · [수정](https://github.com/hibi89/AXI/actions/runs/51909234456) bd40bb721d1ff0eaa8d929852e6f954e97d89597 · [패키지 검사](https://github.com/hibi89/AXI/actions/runs/51909726018) a1730548c70cc64430d48b1d77d1f619318c67f1

정산과 장바구니를 계산한 직후, 결과를 저장하기 전에 버전 2를 활성화하고 버전 1로 복귀시켰다. 시작과 끝에서 버전과 본문 해시가 같았지만 승인 순번은 3에서 9로 바뀌었다. 두 운영체제 모두 기존 코드는 두 결과를 파일에 기록했다. 수정 후 네 경우 모두 HOLD로 끝났고 출력 파일은 없었다.

작업을 시작할 때 해당 노드의 승인 순번을 기록한다. 실행할 때 본문과 함께 조회한 순번을 대조하고 결과를 저장하는 트랜잭션에서 다시 확인한다. 다른 노드의 승인을 철회하는 대조군은 정상 완료했다. 실행 이력에 승인 순번이 없는 기존 AXNODE 작업을 재개하면 node_activation_unknown으로 보류한다. 사용자는 승인을 확인하고 새로 접수해야 한다.

[첫 ZIP 시험](https://github.com/hibi89/AXI/actions/runs/51909470180)에서 이미 교체되어 비활성화된 2번 버전에 promote를 요청해 명령이 거절됐다. 시험 코드를 rollback으로 고치고 같은 ZIP으로 다시 실행했다.

## 재개와 재사용

정산의 승인 변경 전, 변경 직후, 이후 반복에서 재사용한 단계 수는 5 → 0 → 5였다. [ZIP 시험](../../tests/test_change_bundle.py)은 COUNT 단계에서 프로세스를 종료한 뒤 승인 교체와 복귀를 수행했다. 새 프로세스에서 이전 작업을 재개하면 node_activation_changed로 보류하고 새 접수 두 건은 원래 결과 해시를 재현했다. 새 접수의 재사용 단계 수는 0 → 5였다. 모델 호출은 0건이다.

windows-2022 325건 통과·1건 생략, ubuntu-24.04 295건 통과·31건 생략. 두 운영체제에서 빌드한 ZIP의 SHA-256은 1da90cc54e4bb6a77c65d4ea27738600f1716459c508b4b9ff6b98b4d23f730b이다. 이 ZIP은 Python 3.11이 필요하다. 클라우드 합성 입력을 사용했으며 실기기 단절·USB 분리·모델 성능은 평가하지 않았다.

재현 명령은 저장소 루트에서 다음 두 가지다.

    python -I -m unittest discover -s tests -p test_activation_change.py -v
    python -I -m unittest discover -s tests -p test_change_bundle.py -v
