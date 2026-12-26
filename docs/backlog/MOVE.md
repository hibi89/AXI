# MOVE · 단절 대비·USB·휴대폰

[전체 작업표](README.md) · [현재 위치와 이력](LOG.md) · [환경·완료 규칙](README.md#rules) · [원래 단계표](../IMPLEMENTATION_PLAN.md)

PC 기본 독립 실행과 물리 장치별 확장 연구를 각각 판정한다.

13개 묶음 · 72개 세부 작업 · 초기 추정 100~220시간. ID는 고정한다. 확인한 증거가 있을 때만 표시한다.

|이동|작업|선행 묶음|환경|건수|
|---|---|---|---|---:|
|[MOVE01](MOVE.md#move01)|단절 대비 기본 동작|[MODEL02](MODEL.md#model02)|기본|5|
|[MOVE02](MOVE.md#move02)|오프라인 준비와 복구 절차|[WIN03](WIN.md#win03) · [MOVE01](MOVE.md#move01)|Windows|5|
|[MOVE03](MOVE.md#move03)|실제 외부망 차단 후 재시작|[MOVE02](MOVE.md#move02) · [WIN04](WIN.md#win04)|장치+모델|6|
|[MOVE04](MOVE.md#move04)|휴대 자료와 분실 대비|[MOVE02](MOVE.md#move02)|기본|5|
|[MOVE05](MOVE.md#move05)|물리 USB와 Windows 왕복|[MOVE04](MOVE.md#move04) · [NODE07](NODE.md#node07)|USB|8|
|[MOVE06](MOVE.md#move06)|Pocket 열람 기준|[BASE01](BASE.md#base01)|기본|5|
|[MOVE07](MOVE.md#move07)|Android 외장 자료 접근|[MOVE06](MOVE.md#move06)|Android|6|
|[MOVE08](MOVE.md#move08)|iOS 외장 자료 접근|[MOVE06](MOVE.md#move06)|iOS|6|
|[MOVE09](MOVE.md#move09)|Android 왕복과 PC 연동|[MOVE07](MOVE.md#move07) · [MOVE05](MOVE.md#move05)|Android+USB|6|
|[MOVE10](MOVE.md#move10)|iOS 왕복과 PC 연동|[MOVE08](MOVE.md#move08) · [MOVE05](MOVE.md#move05)|iOS+USB|6|
|[MOVE11](MOVE.md#move11)|Android 단독 추론 연구|[MOVE07](MOVE.md#move07) · [MOVE04](MOVE.md#move04)|Android+모델|5|
|[MOVE12](MOVE.md#move12)|iOS 단독 추론 연구|[MOVE08](MOVE.md#move08) · [MOVE04](MOVE.md#move04)|iOS+모델|5|
|[MOVE13](MOVE.md#move13)|휴대 연구 종료 판단|[MOVE03](MOVE.md#move03) · [MOVE09](MOVE.md#move09) · [MOVE10](MOVE.md#move10) · [MOVE11](MOVE.md#move11) · [MOVE12](MOVE.md#move12)|독립|4|

## MOVE01

**단절 대비 기본 동작** · S05 S20 · 기본

선행 [MODEL02](MODEL.md#model02)  
검토 위치 [ACCEPTANCE.md](../../docs/offline/ACCEPTANCE.md) · [test_offline_continuity.py](../../tests/test_offline_continuity.py) · [test_offline_ask.py](../../tests/test_offline_ask.py)  
남길 증거 — 모델 없는 단절 모의 결과

- [ ] `MOVE01-01` 새 프로세스에서 로그인·다운로드 없이 기본 기능을 여는지 확인한다. 연결 감시 범위를 기록한다.
- [ ] `MOVE01-02` 모델 주소가 없는 상태에서 정산 150과 충돌 보류를 확인한다.
- [ ] `MOVE01-03` Python 정적 검토가 사용자 코드를 실행하지 않고 결함 위치를 반환하는지 확인한다.
- [ ] `MOVE01-04` 한글 자료에서 원문과 줄 번호를 확인한다. 무관한 질문에서는 근거 부족으로 보류한다.
- [ ] `MOVE01-05` 외부 연결 시도와 모델 호출을 각각 집계한다. 모의 시험과 OS 차단 시험은 따로 남긴다.

## MOVE02

**오프라인 준비와 복구 절차** · S03 S20 · Windows

선행 [WIN03](WIN.md#win03) · [MOVE01](MOVE.md#move01)  
검토 위치 [PORTABLE.md](../../docs/offline/PORTABLE.md) · [COLD_RESTORE.md](../../docs/COLD_RESTORE.md) · [verify-portable.ps1](../../packaging/verify-portable.ps1)  
남길 증거 — 사전 준비 목록과 깨끗한 복원 증거

- [ ] `MOVE02-01` 앱·개인 작업공간·모델·규칙·검증 자료를 분리해 필요한 준비물과 권리를 적는다.
- [ ] `MOVE02-02` 앱 파일 목록과 신뢰할 검증기를 별도로 보관한다. 바뀐 목록과 누락 파일은 실행 전에 거부한다.
- [ ] `MOVE02-03` 대상에 시스템 Python이 없어도 준비한 개인용 폴더의 진단이 동작하는지 확인한다.
- [ ] `MOVE02-04` 빈 위치에서 원장을 복원한다. 기존 작업공간이 있으면 덮어쓰지 않는다.
- [ ] `MOVE02-05` 복원한 노드의 자료·검수기·권한을 비교한다. 원본의 승인을 조용히 재사용하지 않는다.

## MOVE03

**실제 외부망 차단 후 재시작** · S05 S20 · 장치+모델

선행 [MOVE02](MOVE.md#move02) · [WIN04](WIN.md#win04)  
검토 위치 [ACCEPTANCE.md](../../docs/offline/ACCEPTANCE.md) · [READINESS.md](../../docs/offline/READINESS.md)  
남길 증거 — PC 독립 실행 인수 기록

- [ ] `MOVE03-01` 허용된 별도 장치에서 외부망이 끊긴 상태로 재부팅한다. 준비 이전과 이후를 구분한다.
- [ ] `MOVE03-02` 앱의 DNS·로그인·외부 요청 시도를 OS에서 관찰한다. 로컬 모델 통신과 구분한다.
- [ ] `MOVE03-03` 모델 없이 I1의 기본 과제를 반복한다. 새 설치나 계정 입력이 없어야 한다.
- [ ] `MOVE03-04` 보유 모델로 한국어 대화와 자료 질문을 실행한다. 발췌와 실제 답의 근거를 확인한다.
- [ ] `MOVE03-05` 생성 도중 모델을 끈 뒤 원문과 이전 결과를 연다. 복구 후 고정값과 미완료 작업을 확인한다.
- [ ] `MOVE03-06` 백업에서 새 환경으로 복원한다. 복구 시간과 데이터 누락·중복 효과를 기록한다.

## MOVE04

**휴대 자료와 분실 대비** · S03 S20 · 기본

선행 [MOVE02](MOVE.md#move02)  
검토 위치 [COLD_RESTORE.md](../../docs/COLD_RESTORE.md) · [PORTABLE.md](../../docs/offline/PORTABLE.md)  
남길 증거 — 자산별 반출·복구 가능 범위

- [ ] `MOVE04-01` 휴대할 앱·자료·모델·AXNODE를 사용자가 항목별로 선택하게 한다. 기본값에 개인 자료를 넣지 않는다.
- [ ] `MOVE04-02` 장치별 지원 OS·저장 공간·모델 사용권을 확인한다. 이전 불가 항목은 명확히 표시한다.
- [ ] `MOVE04-03` 지원 환경의 검증된 암호화 저장 기능으로 합성 개인 자료를 보호한다. 복구 수단은 휴대 장치와 분리한다.
- [ ] `MOVE04-04` 분실을 가정하고 별도 백업과 복구 수단으로 새 저장소를 복원한다. 복구 불가 항목을 집계한다.
- [ ] `MOVE04-05` 이동 후 임시 파일·최근 문서·진단 로그에 합성 표식이 남는 위치를 조사한다. 보장하지 못한 범위를 공개한다.

## MOVE05

**물리 USB와 Windows 왕복** · S03 S20 · USB

선행 [MOVE04](MOVE.md#move04) · [NODE07](NODE.md#node07)  
검토 위치 [portable.py](../../packaging/portable.py) · [PORTABLE.md](../../docs/offline/PORTABLE.md) · [summary.md](../../reports/51953550425/summary.md)  
남길 증거 — 서로 다른 두 PC의 사본·원본 대조

- [ ] `MOVE05-01` 승인된 합성 사본으로 두 Windows 장치의 사전 조건과 드라이브 문자를 기록한다.
- [ ] `MOVE05-02` 연결만 해서는 실행·자동 복사 0건임을 확인한다. 직접 실행과 선택 복사 경로를 구분한다.
- [ ] `MOVE05-03` 드라이브 문자를 바꿔도 파일 검증과 자료 해소가 정상인지 확인한다.
- [ ] `MOVE05-04` 용량 부족을 재현한다. 이전 완료본을 보존하고 부분 복사본을 활성화하지 않는다.
- [ ] `MOVE05-05` 전송 중 분리 시험은 전용 시험 매체와 폐기 가능한 자료에서만 수행한다. 재연결 후 마지막 정상본을 확인한다.
- [ ] `MOVE05-06` PC A에서 중단하고 B에서 재승인 후 재개한다. A로 돌아왔을 때 완료 효과가 하나여야 한다.
- [ ] `MOVE05-07` 두 PC가 각각 수정한 상태에서 충돌 목록을 표시한다. 원본 선택 전 어느 쪽도 덮어쓰지 않는다.
- [ ] `MOVE05-08` 철회된 버전의 사본을 대조한다. 최신 승인 확인이 안 되면 변경 작업을 보류한다.

## MOVE06

**Pocket 열람 기준** · S19 S20 · 기본

선행 [BASE01](BASE.md#base01)  
검토 위치 [AXI-Pocket.html](../../packaging/AXI-Pocket.html) · [test_pocket.py](../../tests/test_pocket.py) · [summary.md](../../reports/51946956869/summary.md)  
남길 증거 — 브라우저별 입력·출력 비교표

- [ ] `MOVE06-01` PC와 Pocket에서 동일한 표·파일 순서·질문을 사용한다. 값과 영수증의 비교 범위를 고정한다.
- [ ] `MOVE06-02` 긴 셀·한글·빈 값·충돌 자료를 작은 화면에서 확인한다. 차이가 나면 원문을 보존한다.
- [ ] `MOVE06-03` AXNODE의 형식 확인과 승인 상태를 구분한다. 파일을 열어도 실행되지 않아야 한다.
- [ ] `MOVE06-04` 검증용 브라우저 기능이 없으면 미확인으로 표시한다. 확인하지 않은 해시를 성공 처리하지 않는다.
- [ ] `MOVE06-05` 열람 취소와 화면 닫기 후 사용자 파일의 변경·외부 전송을 확인한다.

## MOVE07

**Android 외장 자료 접근** · S19 S20 · Android

선행 [MOVE06](MOVE.md#move06)  
검토 위치 [FINAL_BLUEPRINT.md](../../docs/FINAL_BLUEPRINT.md) · [AXI-Pocket.html](../../packaging/AXI-Pocket.html)  
남길 증거 — Android 버전·기기별 열람 가능 목록

- [ ] `MOVE07-01` 외부 저장소 선택과 권한 회수를 실기기에서 기록한다. 지원하지 않는 동작을 구분한다.
- [ ] `MOVE07-02` 파일 선택을 취소하고 권한을 거부한다. 이전 선택이 재사용되거나 자료가 복사되지 않아야 한다.
- [ ] `MOVE07-03` 오프라인으로 표와 노드 정보를 연다. I6의 PC 결과와 비교하고 화면 잘림을 기록한다.
- [ ] `MOVE07-04` HTML 열람이 제한될 때 안내 경로를 시험한다. 실제 열지 못한 기능은 지원 목록에서 제외한다.
- [ ] `MOVE07-05` 앱 전환과 저장장치 분리 후 다시 연다. 마지막 확인 상태와 접근 권한을 재검사한다.
- [ ] `MOVE07-06` 세션 종료 후 남은 자료와 임시 사본을 기록한다. 사용자에게 제거 방법을 보여 준다.

## MOVE08

**iOS 외장 자료 접근** · S19 S20 · iOS

선행 [MOVE06](MOVE.md#move06)  
검토 위치 [FINAL_BLUEPRINT.md](../../docs/FINAL_BLUEPRINT.md) · [AXI-Pocket.html](../../packaging/AXI-Pocket.html)  
남길 증거 — iOS 버전·기기별 열람 가능 목록

- [ ] `MOVE08-01` 파일 앱 경유와 미리보기 제한를 실기기에서 기록한다. 지원하지 않는 동작을 구분한다.
- [ ] `MOVE08-02` 파일 선택을 취소하고 권한을 거부한다. 이전 선택이 재사용되거나 자료가 복사되지 않아야 한다.
- [ ] `MOVE08-03` 오프라인으로 표와 노드 정보를 연다. I6의 PC 결과와 비교하고 화면 잘림을 기록한다.
- [ ] `MOVE08-04` HTML 열람이 제한될 때 안내 경로를 시험한다. 실제 열지 못한 기능은 지원 목록에서 제외한다.
- [ ] `MOVE08-05` 앱 전환과 저장장치 분리 후 다시 연다. 마지막 확인 상태와 접근 권한을 재검사한다.
- [ ] `MOVE08-06` 세션 종료 후 남은 자료와 임시 사본을 기록한다. 사용자에게 제거 방법을 보여 준다.

## MOVE09

**Android 왕복과 PC 연동** · S19 S20 · Android+USB

선행 [MOVE07](MOVE.md#move07) · [MOVE05](MOVE.md#move05)  
검토 위치 [ULTIMATE_BLUEPRINT.md](../../docs/ULTIMATE_BLUEPRINT.md) · [COLD_RESTORE.md](../../docs/COLD_RESTORE.md)  
남길 증거 — Android 왕복 시간·충돌·잔류 자료

- [ ] `MOVE09-01` 읽기 전용 Pocket과 별개로 지원 앱의 사용자 승인 가져오기·내보내기 범위를 정의한다.
- [ ] `MOVE09-02` PC에서 중단한 합성 작업을 폰에서 확인한다. 복사 대상과 필요한 권한을 먼저 표시한다.
- [ ] `MOVE09-03` 폰에서 승인한 작은 변경을 PC로 돌려보낸다. 이전 버전과 결과 해시를 대조한다.
- [ ] `MOVE09-04` 연결을 도중에 끊는다. 재전송 후 중복 반영·누락이 없어야 한다.
- [ ] `MOVE09-05` 폰과 PC에서 각각 편집한 충돌본을 보존한다. 선택 전에는 최신 시각만으로 자동 합치지 않는다.
- [ ] `MOVE09-06` 연동 중 실제 계산을 수행한 기기와 통신 범위를 표시한다. PC에서 한 계산을 폰 단독 성능에 넣지 않는다.

## MOVE10

**iOS 왕복과 PC 연동** · S19 S20 · iOS+USB

선행 [MOVE08](MOVE.md#move08) · [MOVE05](MOVE.md#move05)  
검토 위치 [ULTIMATE_BLUEPRINT.md](../../docs/ULTIMATE_BLUEPRINT.md) · [COLD_RESTORE.md](../../docs/COLD_RESTORE.md)  
남길 증거 — iOS 왕복 시간·충돌·잔류 자료

- [ ] `MOVE10-01` 읽기 전용 Pocket과 별개로 지원 앱의 사용자 승인 가져오기·내보내기 범위를 정의한다.
- [ ] `MOVE10-02` PC에서 중단한 합성 작업을 폰에서 확인한다. 복사 대상과 필요한 권한을 먼저 표시한다.
- [ ] `MOVE10-03` 폰에서 승인한 작은 변경을 PC로 돌려보낸다. 이전 버전과 결과 해시를 대조한다.
- [ ] `MOVE10-04` 연결을 도중에 끊는다. 재전송 후 중복 반영·누락이 없어야 한다.
- [ ] `MOVE10-05` 폰과 PC에서 각각 편집한 충돌본을 보존한다. 선택 전에는 최신 시각만으로 자동 합치지 않는다.
- [ ] `MOVE10-06` 연동 중 실제 계산을 수행한 기기와 통신 범위를 표시한다. PC에서 한 계산을 폰 단독 성능에 넣지 않는다.

## MOVE11

**Android 단독 추론 연구** · S05 S20 · Android+모델

선행 [MOVE07](MOVE.md#move07) · [MOVE04](MOVE.md#move04)  
검토 위치 [FINAL_BLUEPRINT.md](../../docs/FINAL_BLUEPRINT.md) · [EXPERIMENT_PROTOCOL.md](../../docs/EXPERIMENT_PROTOCOL.md)  
남길 증거 — Android 단독 실행의 지원 한계

- [ ] `MOVE11-01` 기기 내 실행 가능한 런타임과 보유 모델의 사용권·파일 크기·요구 메모리를 확인한다.
- [ ] `MOVE11-02` PC·외부망 없이 질문과 근거 조회를 실행한다. 실제 기기 내 호출 증거를 남긴다.
- [ ] `MOVE11-03` 기본 규칙과 생성 기능의 지연·메모리·전력·발열을 따로 기록한다.
- [ ] `MOVE11-04` 자원 상한과 앱 중단 시 작업을 보존한다. 재시작 뒤 자료와 모델 버전을 다시 확인한다.
- [ ] `MOVE11-05` 기기·OS별로 검증한 조합과 지원할 수 없는 조합을 근거와 함께 구분한다.

## MOVE12

**iOS 단독 추론 연구** · S05 S20 · iOS+모델

선행 [MOVE08](MOVE.md#move08) · [MOVE04](MOVE.md#move04)  
검토 위치 [FINAL_BLUEPRINT.md](../../docs/FINAL_BLUEPRINT.md) · [EXPERIMENT_PROTOCOL.md](../../docs/EXPERIMENT_PROTOCOL.md)  
남길 증거 — iOS 단독 실행의 지원 한계

- [ ] `MOVE12-01` 기기 내 실행 가능한 런타임과 보유 모델의 사용권·파일 크기·요구 메모리를 확인한다.
- [ ] `MOVE12-02` PC·외부망 없이 질문과 근거 조회를 실행한다. 실제 기기 내 호출 증거를 남긴다.
- [ ] `MOVE12-03` 기본 규칙과 생성 기능의 지연·메모리·전력·발열을 따로 기록한다.
- [ ] `MOVE12-04` 자원 상한과 앱 중단 시 작업을 보존한다. 재시작 뒤 자료와 모델 버전을 다시 확인한다.
- [ ] `MOVE12-05` 기기·OS별로 검증한 조합과 지원할 수 없는 조합을 근거와 함께 구분한다.

## MOVE13

**휴대 연구 종료 판단** · S19 S20 · 독립

선행 [MOVE03](MOVE.md#move03) · [MOVE09](MOVE.md#move09) · [MOVE10](MOVE.md#move10) · [MOVE11](MOVE.md#move11) · [MOVE12](MOVE.md#move12)  
검토 위치 [ULTIMATE_BLUEPRINT.md](../../docs/ULTIMATE_BLUEPRINT.md) · [ACCEPTANCE.md](../../docs/offline/ACCEPTANCE.md)  
남길 증거 — 기기·기능별 지원과 제한 표

- [ ] `MOVE13-01` Windows·USB·Android·iOS별 열람·복사·연동·단독 추론 결과를 별도로 대조한다.
- [ ] `MOVE13-02` 왕복 후 중복 효과·자료 잔류·복구 가능 여부와 사용자 승인 이력을 독립 검토한다.
- [ ] `MOVE13-03` 미지원·미실행 기능은 지원 주장과 구분한다. 다음 장치 검증에 필요한 입력을 남긴다.
- [ ] `MOVE13-04` PC 인수와 휴대 연구의 결론을 분리해 소유자에게 제출한다. 미확인 기능을 포함한 전체 완성을 선언하지 않는다.

[진행 기록 갱신](LOG.md) · [전체 작업표로 돌아가기](README.md)
