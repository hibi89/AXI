# 자료와 절차를 독립적으로 고정하는 정산 예제

Python 3.11이 설치된 신뢰하는 빈 폴더에 [연구 빌드](../packaging/AXI-a3e344e.zip)를 푼다. 원본 데이터와 인증 정보는 넣지 않는다. 아래 예제는 PowerShell에서 실행한다. 새 폴더에서 최초 등록하는 버전 1을 사용한다.

```powershell
python -I axi.pyz asset register fixtures/adjustments.json
$First = python -I axi.pyz task submit --spec fixtures/settlement.json --asset rates 1 | ConvertFrom-Json
python -I axi.pyz run $First.run_id
python -I axi.pyz experience extract $First.run_id --strategy compact.v2
python -I axi.pyz experience verify settlement.receipt 1
python -I axi.pyz experience promote settlement.receipt 1 --reason synthetic-demo
$Node = python -I axi.pyz node export settlement.receipt | ConvertFrom-Json
$Next = python -I axi.pyz task submit --spec fixtures/settlement.json --asset rates 1 | ConvertFrom-Json
python -I axi.pyz node run $Node.file $Next.run_id
python -I axi.pyz report --run $Next.run_id
python -I axi.pyz audit
```

기본 합계 150에서 두 고유 항목의 금액을 각각 5만큼 보정하면 160이다. `.axi/objects`에서 마지막 영수증의 artifact와 이름이 같은 JSON을 확인한다. audit은 현재 디렉터리의 저장소만 읽는다. CLEAN은 구현된 검사에서 문제가 발견되지 않았다는 의미다. 검수 결과로 자동 승격하지 않는다.

두 번째 자료는 별도 JSON 복사본의 values.shop을 -7로 바꿔 등록한다. 새 요청에 --asset rates 2를 사용하면 136이 된다. 이전 버전은 --asset rates 1로 지정한다. 사용 권한을 철회하는 asset revoke 명령은 취소할 수 없다. 검증용 복사본에서만 사용한다. 회수한 자료가 연결된 과거 실행 이력은 남으며 audit에서 표시한다.
