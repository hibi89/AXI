# S05 · 로컬 모델 요청 전 점검

[소스 deb8a0caf8df6ee3937b8dd0abad23c5a3d5d41f](https://github.com/hibi89/AXI/actions/runs/51872973618) · [압축본 0c1b4e5aa02076402974739aea50e7be0c9b5f62](https://github.com/hibi89/AXI/actions/runs/51873074595)

[Ollama 클라우드 안내](https://docs.ollama.com/cloud)에 따라 루프백 주소만으로 로컬 추론을 단정할 수 없다. [모델 목록](https://docs.ollama.com/api/tags)에서 지정한 GGUF 항목의 이름, 크기, 다이제스트와 양자화를 확인한다. [서버의 클라우드 기능 비활성화](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)는 별도 설정이다. AXI는 서버 설정을 변경하지 않는다.

- [메타데이터 단위 시험](../../tests/test_inventory.py)에서 대상 부재, 중복, 원격 호스트, 원격 모델, 크기 0, 잘못된 다이제스트, 상세 정보 누락을 주입했다. 일곱 경우 모두 목록 요청만 발생했다. cloud 문자열이 포함된 ID는 연결 전 거절했다. 같은 어댑터의 두 번째 시도에서 다이제스트 변경을 확인하면 생성 요청을 중단했다.
- [루프백 HTTP 시험](../../tests/test_wire.py)은 임시 포트에서 고정 계획과 가상 토큰 수를 반환한다. 없는 모델은 목록 조회만 진행하고, 존재하는 합성 항목은 목록 조회 후 생성 요청을 한 번 보낸다. 정산 결과는 150이다. 실제 Ollama 엔진 또는 모델 가중치를 사용하지 않았다.
- [압축본 시험](../../tests/test_model_bundle.py)은 ZIP 전체와 내부 파일을 검증하고 새 디렉터리에서 doctor --model을 호출한다. 압축본 211233 bytes, SHA-256 e63d11cdbe5db00f3400f0ff7e8417bf3b024624cbb32db9e74fffabbe942f1d.

[Windows Server 2022](https://github.com/hibi89/AXI/actions/runs/51873074595/job/160374623500) 97건 통과. [Ubuntu 24.04](https://github.com/hibi89/AXI/actions/runs/51873074595/job/160374623865) 91건 통과, 데스크톱 4건과 PowerShell 2건 생략. 두 환경 모두 실제 서버 확인은 unavailable, 추론은 NOT_RUN이었다. 임시 모의 서버 시험은 양쪽에서 통과했다.

## 검증 범위와 남은 과제

|구간|재현 경로|한계와 다음 확인|
|---|---|---|
|S01–S04|[기본 동작](../../tests/test_core.py), [작업 제어](../../tests/test_control.py), [종료 복구](../../tests/test_crash.py)|합성 작업공간에서 확인했다. 물리적 매체 고장 복구와 다중 프로세스 장기 부하는 별도다.|
|S05–S08|[모델 연결](../../tests/test_wire.py), [Backend40](../../tests/test_backend40.py)|공개 입력과 모의 응답만으로 실제 모델 문제 해결 능력을 판단할 수 없다.|
|S09–S12|[등록](../../tests/test_registry.py), [자료](../../tests/test_assets.py), [노드](../../tests/test_node.py)|현재 구현한 형식의 부분집합이며 외부 구현과 호환성 검증은 남았다.|
|S13–S16|[그래프](../../tests/test_graph.py), [식 검증](../../tests/test_transform.py), [버전 교체](../../tests/test_crash.py)|제한된 연산과 사용자 승인 기반이다. 일반 과제에서 실패 원인을 찾아 절차를 수정하는 능력은 미입증이다.|
|S17–S18|[비용 비교](../51871972310/summary.md), [분야별 시험](../51872671384/summary.md)|공개된 합성 작업이다. 비공개 미지 과제, 동일 실제 모델 B0–B5와 독립 채점이 남았다.|
|S19–S20|[작업대](../../tests/test_desk.py), [기록 이전](../../tests/test_transfer.py), [업그레이드](../../tests/test_upgrade.py)|Windows Server 환경에서 확인했다. Windows 11과 GTX 1050 Ti 4GB 환경의 실측 및 8시간 연속 운전은 미실시다.|

이 표는 시험 위치를 정리한 자료다. 최종 승인이나 독립 검수를 대체하지 않는다.
