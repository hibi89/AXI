# AXI 실험 기록 찾아보기

2026년 12월 25~26일 · [중단 지점](RESUME.md) · [남은 일과 완료 조건](NEXT_STEPS.md) · [당시 진척 원문](../STATUS.md)

각 시각은 한국 시간 기준 기록 시각이다. 같은 시험을 여러 운영체제에서 반복하거나 기존 검사를 다시 실행한 수가 포함되므로 행별 건수를 합산하지 않는다. 아래 89개 기록은 진척 문서의 시각별 대표 보고서다. 추가 비교와 실패 이력은 별도로 연결했다. 코드와 패키지는 보고서 안의 커밋을 따른다.

## 먼저 볼 실패와 수정

|문제|결과와 한계|
|---|---|
|Windows 설치 검사 중단|[실패](https://github.com/hibi89/AXI/actions/runs/51760134066) 후 해시 확인 방식을 바꾸고 [재검사](https://github.com/hibi89/AXI/actions/runs/51760391655)했다.|
|모델 생성 전 보류를 실패로 집계|[240행 집계 수정](../reports/51924940884/summary.md)에서 분모를 보존하고 미실행과 시도 후 실패를 구분했다.|
|메뉴 변경으로 복원·승인 검사가 다른 항목 실행|[실패와 재검사](../reports/51934682003/summary.md)에 취소 실행도 보존했다.|
|예시만으로 잘못된 식을 확정|[질문 비용](../reports/51932811443/summary.md) → [새 입력과 숨은 상한](../reports/51933354829/summary.md) → [같은 답 반복 개선](../reports/51933588249/summary.md). 12개 후보 식에 한정한다.|
|사용자가 아는 예외를 놓침|[추가 입력 비교](../reports/51934784762/summary.md)에서 27개를 격리했다. [알려진 상한 비교](../reports/51937094464/summary.md)는 별도 56과제다.|
|격리 후 같은 오답 규칙 재등록|[재현 기록](../reports/51938330662/summary.md). [반례 고정](../reports/51940508262/summary.md) 후 같은 실패 25개를 격리했다. 정답 복구는 별도 작업이다.|
|Windows 설치 파일 누락|AXI-3c7ee2b.zip과 AXI-c47f5c1.zip은 제외한다. [수정과 재검사](../reports/51948591874/summary.md)를 확인한다.|
|환경·출력 변경 시 사전 판정 불일치|[기존 ZIP 비교](https://github.com/hibi89/AXI/actions/runs/51954565150)와 [정산 재계산 규약](EXECUTION_SCOPE_V1.md)을 구분한다.|

## 시각별 보고서

|월일 시각|실험과 구현|실행 번호|
|---|---|---|
|12-26 저녁|[사전 판정과 실제 실행 일치](../reports/51955560403/summary.md)|[51955560403](https://github.com/hibi89/AXI/actions/runs/51955560403)|
|12-26 저녁|[강제 종료 네 지점 · 단기](../reports/51951347549/summary.md) · [60분 복구](../reports/51951347549/endurance.md)|[51951347549](https://github.com/hibi89/AXI/actions/runs/51951347549)|
|12-26 저녁|[ZIP에서 Windows 휴대 폴더 만들기](../reports/51953550425/summary.md)|[51953550425](https://github.com/hibi89/AXI/actions/runs/51953550425)|
|12-26 저녁|[오프라인 재고 중복 제거와 합계](../reports/51952858411/summary.md)|[51952858411](https://github.com/hibi89/AXI/actions/runs/51952858411)|
|12-26 저녁|[경험 목록 질의 비용](../reports/51951971799/summary.md)|[51951971799](https://github.com/hibi89/AXI/actions/runs/51951971799)|
|12-26 저녁|[짧은 대화 문맥과 생략 범위](../reports/51950987890/summary.md)|[51950987890](https://github.com/hibi89/AXI/actions/runs/51950987890)|
|12-26 저녁|[표 조회 메모리 사용량](../reports/51950215042/summary.md)|[51950215042](https://github.com/hibi89/AXI/actions/runs/51950215042)|
|12-26 저녁|[Windows 90분 단절 모의 운전](../reports/51940976138/summary.md)|[51940976138](https://github.com/hibi89/AXI/actions/runs/51940976138)|
|12-26 저녁|[Python 흐름 검토](../reports/51949634088/summary.md)|[51949634088](https://github.com/hibi89/AXI/actions/runs/51949634088)|
|12-26 저녁|[Windows 설치 수정과 통합 재검사](../reports/51948591874/summary.md)|[51948591874](https://github.com/hibi89/AXI/actions/runs/51948591874)|
|12-26 저녁|[예제로 상한 탐색 및 설치 실패](../reports/51948028864/summary.md)|[51948028864](https://github.com/hibi89/AXI/actions/runs/51948028864)|
|12-26 저녁|[Pocket AXNODE 열람과 브라우저 화면](../reports/51946956869/summary.md)|[51946956869](https://github.com/hibi89/AXI/actions/runs/51946956869)|
|12-26 저녁|[Pocket 표 조회와 PC 대조](../reports/51946365966/summary.md)|[51946365966](https://github.com/hibi89/AXI/actions/runs/51946365966)|
|12-26 저녁|[재교육한 AXNODE의 복원과 승인 범위](../reports/51945635837/summary.md)|[51945635837](https://github.com/hibi89/AXI/actions/runs/51945635837)|
|12-26 저녁|[상한과 구간 재교육 25개](../reports/51945500777/summary.md)|[51945500777](https://github.com/hibi89/AXI/actions/runs/51945500777)|
|12-26 저녁|[과거 오답 재질문과 잘못된 답 대조](../reports/51944221382/summary.md)|[51944221382](https://github.com/hibi89/AXI/actions/runs/51944221382)|
|12-26 저녁|[오프라인 CSV·TSV 원문과 충돌 확인](../reports/51943696686/summary.md)|[51943696686](https://github.com/hibi89/AXI/actions/runs/51943696686)|
|12-26 저녁|[경험과 작업 명세의 사전 대조](../reports/51942731429/summary.md)|[51942731429](https://github.com/hibi89/AXI/actions/runs/51942731429)|
|12-26 저녁|[한영 경험 검색과 버전 선택](../reports/51941830114/summary.md)|[51941830114](https://github.com/hibi89/AXI/actions/runs/51941830114)|
|12-26 저녁|[다중 프로세스 재접수](../reports/51940676325/summary.md)|[51940676325](https://github.com/hibi89/AXI/actions/runs/51940676325)|
|12-26 저녁|[반례 고정 전후 같은 오답 25건](../reports/51940508306/summary.md)|[51940508306](https://github.com/hibi89/AXI/actions/runs/51940508306)|
|12-26 저녁|[첫 반례 고정 ZIP](../reports/51940508262/summary.md)|[51940508262](https://github.com/hibi89/AXI/actions/runs/51940508262)|
|12-26 저녁|[두 Windows 환경 간 검증 파일 복원](../reports/51940218536/summary.md)|[51940218536](https://github.com/hibi89/AXI/actions/runs/51940218536)|
|12-26 저녁|[동시 재접수 결함 수정과 재현](../reports/51940090233/summary.md)|[51940090233](https://github.com/hibi89/AXI/actions/runs/51940090233)|
|12-26 저녁|[최초 반례 고정 소스의 Windows 재접수 오류](../reports/51938532709/summary.md)|[51938532709](https://github.com/hibi89/AXI/actions/runs/51938532709)|
|12-26 20:00|[결과 상한을 지정한 합계 규칙 재교육](../reports/51937094363/summary.md)|[51937094363](https://github.com/hibi89/AXI/actions/runs/51937094363)|
|12-26 19:44|[AX ZERO에 사용자 예외 사례 추가](../reports/51935390775/summary.md)|[51935390775](https://github.com/hibi89/AXI/actions/runs/51935390775)|
|12-26 19:37|[AX ZERO 질문 선택과 Windows 메뉴 수정](../reports/51934682003/summary.md)|[51934682003](https://github.com/hibi89/AXI/actions/runs/51934682003)|
|12-26 19:07|[Windows 2022 → 2025 → 2022 클라우드 사본 검증](../reports/51932305015/summary.md)|[51932305015](https://github.com/hibi89/AXI/actions/runs/51932305015)|
|12-26 19:04|[Windows 휴대 폴더 이동과 실행 전 대조](../reports/51931241537/summary.md)|[51931241537](https://github.com/hibi89/AXI/actions/runs/51931241537)|
|12-26 19:01|[오프라인 사본의 재검증 실패 대조](../reports/51930991262/summary.md)|[51930991262](https://github.com/hibi89/AXI/actions/runs/51930991262)|
|12-26 18:49|[예제로 가르치기·별도 정답 입력·AXNODE 이동 후 재검증](../reports/51929794160/summary.md)|[51929794160](https://github.com/hibi89/AXI/actions/runs/51929794160)|
|12-26 18:24|[AX ZERO 방식으로 찾은 계산식을 AXNODE로 옮겨 실행](../reports/51927033111/summary.md)|[51927033111](https://github.com/hibi89/AXI/actions/runs/51927033111)|
|12-26 18:03|[모델을 호출하지 못한 과제의 집계 수정](../reports/51924940884/summary.md)|[51924940884](https://github.com/hibi89/AXI/actions/runs/51924940884)|
|12-26 17:54|[서로 다른 AXI 프로세스의 동시 생성 요청 제한](../reports/51923951224/summary.md)|[51923951224](https://github.com/hibi89/AXI/actions/runs/51923951224)|
|12-26 17:41|[작업공간 메뉴에서 두 백업의 승인 충돌 확인](../reports/51922627280/summary.md)|[51922627280](https://github.com/hibi89/AXI/actions/runs/51922627280)|
|12-26 17:30|[두 오프라인 백업에서 독립된 작업과 철회 충돌 찾기](../reports/51921281062/summary.md)|[51921281062](https://github.com/hibi89/AXI/actions/runs/51921281062)|
|12-26 17:17|[오프라인 복원 두 번에 걸친 정산 실행과 승인 철회](../reports/51919916075/summary.md)|[51919916075](https://github.com/hibi89/AXI/actions/runs/51919916075)|
|12-26 17:09|[승인 대조와 실행의 파일 읽기 비용](../reports/51919247026/summary.md)|[51919247026](https://github.com/hibi89/AXI/actions/runs/51919247026)|
|12-26 16:59|[AXNODE 목차와 본문의 분할 읽기](../reports/51918028459/summary.md)|[51918028459](https://github.com/hibi89/AXI/actions/runs/51918028459)|
|12-26 16:47|[AXNODE 한글 섹터 목차와 본문 해시 대조](../reports/51916805001/summary.md)|[51916805001](https://github.com/hibi89/AXI/actions/runs/51916805001)|
|12-26 16:34|[연구 자료와 판정 변화 대조](../reports/51915578259/summary.md)|[51915578259](https://github.com/hibi89/AXI/actions/runs/51915578259)|
|12-26 16:21|[저장된 연구 판정 재검토](../reports/51914339899/summary.md)|[51914339899](https://github.com/hibi89/AXI/actions/runs/51914339899)|
|12-26 16:11|[오프라인 연구 자료의 적용 조건과 변경 검토](../reports/51913192954/summary.md)|[51913192954](https://github.com/hibi89/AXI/actions/runs/51913192954)|
|12-26 16:01|[동명 문서의 인용과 선택 순서](../reports/51912129029/summary.md)|[51912129029](https://github.com/hibi89/AXI/actions/runs/51912129029)|
|12-26 15:52|[로컬 모델 전송 중단과 원문 유지](../reports/51911194685/summary.md)|[51911194685](https://github.com/hibi89/AXI/actions/runs/51911194685)|
|12-26 15:41|[연결된 계산의 재사용 범위](../reports/51909893339/summary.md)|[51909893339](https://github.com/hibi89/AXI/actions/runs/51909893339)|
|12-26 15:41|[실행 중 AXNODE 승인 교체 및 복귀](../reports/51909726018/summary.md)|[51909726018](https://github.com/hibi89/AXI/actions/runs/51909726018)|
|12-26 15:24|[AXNODE 승인 조회 원장 연결 재사용](../reports/51907288337/summary.md)|[51907288337](https://github.com/hibi89/AXI/actions/runs/51907288337)|
|12-26 15:07|[AXNODE 실행 전 대조와 승인 복원 후 재현](../reports/51906594146/summary.md)|[51906594146](https://github.com/hibi89/AXI/actions/runs/51906594146)|
|12-26 14:57|[승인한 백업 복사와 강제 종료 복구](../reports/51905504071/summary.md)|[51905504071](https://github.com/hibi89/AXI/actions/runs/51905504071)|
|12-26 14:48|[오프라인 복원과 왕복 이동 전 원본 변경 검사](../reports/51904548130/summary.md)|[51904548130](https://github.com/hibi89/AXI/actions/runs/51904548130)|
|12-26 14:38|[단절 대비 통합 점검](../reports/51903438361/summary.md)|[51903438361](https://github.com/hibi89/AXI/actions/runs/51903438361)|
|12-26 14:27|[설치된 로컬 모델 조회 및 선택](../reports/51902524088/summary.md)|[51902524088](https://github.com/hibi89/AXI/actions/runs/51902524088)|
|12-26 14:19|[독립된 한국어 대화 두 건과 문맥 없는 대조 질문](../reports/51901574236/summary.md)|[51901574236](https://github.com/hibi89/AXI/actions/runs/51901574236)|
|12-26 14:02|[로컬 대화와 세션별 기록 지우기](../reports/51899851116/summary.md)|[51899851116](https://github.com/hibi89/AXI/actions/runs/51899851116)|
|12-26 13:53|[문서 이동과 질문 근거 재확인](../reports/51898898185/summary.md)|[51898898185](https://github.com/hibi89/AXI/actions/runs/51898898185)|
|12-26 13:41|[한국어 문서 항목 대조와 충돌 보류](../reports/51897613969/summary.md)|[51897613969](https://github.com/hibi89/AXI/actions/runs/51897613969)|
|12-26 13:30|[단절 대비 기본 작업 및 선택적 로컬 생성 점검](../reports/51896547495/summary.md)|[51896547495](https://github.com/hibi89/AXI/actions/runs/51896547495)|
|12-26 13:21|[서비스 단절 중 한국어 질문과 로컬 작업](../reports/51895525993/summary.md)|[51895525993](https://github.com/hibi89/AXI/actions/runs/51895525993)|
|12-26 13:13|[재검증 파일로 두 차례 연속 교정](../reports/51894536026/summary.md)|[51894536026](https://github.com/hibi89/AXI/actions/runs/51894536026)|
|12-26 13:02|[자동 수정 후보의 조건 분기 검증](../reports/51893498877/summary.md)|[51893498877](https://github.com/hibi89/AXI/actions/runs/51893498877)|
|12-26 12:50|[계산식 한 곳을 고쳐 반례를 해결하는 실험](../reports/51892338716/summary.md)|[51892338716](https://github.com/hibi89/AXI/actions/runs/51892338716)|
|12-26 12:41|[완료된 오답의 격리와 수정본 검증](../reports/51891330085/summary.md)|[51891330085](https://github.com/hibi89/AXI/actions/runs/51891330085)|
|12-26 12:32|[재접수 전 입력 검사](../reports/51890351980/summary.md)|[51890351980](https://github.com/hibi89/AXI/actions/runs/51890351980)|
|12-26 12:23|[보류 작업의 승인 경로 재확인](../reports/51889354393/summary.md)|[51889354393](https://github.com/hibi89/AXI/actions/runs/51889354393)|
|12-26 12:14|[분야별 실행 현황과 보류 사유](../reports/51888455513/summary.md)|[51888455513](https://github.com/hibi89/AXI/actions/runs/51888455513)|
|12-26 12:05|[표 출력과 Python 정적 검토 비교](../reports/51887530092/summary.md)|[51887530092](https://github.com/hibi89/AXI/actions/runs/51887530092)|
|12-26 11:52|[후속 업무 접수와 주문 이벤트 처리 40건](../reports/51886250474/summary.md)|[51886250474](https://github.com/hibi89/AXI/actions/runs/51886250474)|
|12-26 11:44|[오프라인 출처 자료 판정 40건](../reports/51885339595/summary.md)|[51885339595](https://github.com/hibi89/AXI/actions/runs/51885339595)|
|12-26 11:40|[최초 접수 기록 대조와 결과 누락 검사](../reports/51884942547/summary.md)|[51884942547](https://github.com/hibi89/AXI/actions/runs/51884942547)|
|12-26 11:36|[복원 중 강제 종료와 재시도](../reports/51884488323/summary.md)|[51884488323](https://github.com/hibi89/AXI/actions/runs/51884488323)|
|12-26 11:29|[중단된 작업의 백업과 새 폴더 복원](../reports/51883761980/summary.md)|[51883761980](https://github.com/hibi89/AXI/actions/runs/51883761980)|
|12-26 11:19|[장기 실행 기록과 중간값 저장](../reports/51882645540/summary.md)|[51882645540](https://github.com/hibi89/AXI/actions/runs/51882645540)|
|12-26 11:08|[강제 종료된 연결 작업 복구](../reports/51881524055/summary.md)|[51881524055](https://github.com/hibi89/AXI/actions/runs/51881524055)|
|12-26 10:59|[승인된 계산식 연결과 영향 추적](../reports/51880548935/summary.md)|[51880548935](https://github.com/hibi89/AXI/actions/runs/51880548935)|
|12-26 10:49|[경험 재검증과 이전 결과 추적](../reports/51879569619/summary.md)|[51879569619](https://github.com/hibi89/AXI/actions/runs/51879569619)|
|12-26 10:39|[실행 기록 검증과 재사용 비용](../reports/51878519934/summary.md)|[51878519934](https://github.com/hibi89/AXI/actions/runs/51878519934)|
|12-26 10:32|[모델 고정과 과제별 비교](../reports/51877577274/summary.md)|[51877577274](https://github.com/hibi89/AXI/actions/runs/51877577274)|
|12-26 10:22|[결과 재사용과 계산식 비용](../reports/51876647973/summary.md)|[51876647973](https://github.com/hibi89/AXI/actions/runs/51876647973)|
|12-26 10:14|[자동 실행 경로](../reports/51875724721/summary.md)|[51875724721](https://github.com/hibi89/AXI/actions/runs/51875724721)|
|12-26 10:08|[입력 규모별 정산 비용과 체크포인트 복사](../reports/51875056182/summary.md)|[51875056182](https://github.com/hibi89/AXI/actions/runs/51875056182)|
|12-26 10:03|[이동한 작업공간의 권한 확인](../reports/51874551724/summary.md)|[51874551724](https://github.com/hibi89/AXI/actions/runs/51874551724)|
|12-26 09:57|[모델 고정과 복원](../reports/51873967880/summary.md)|[51873967880](https://github.com/hibi89/AXI/actions/runs/51873967880)|
|12-26 09:49|[설치 모델 확인과 오프라인 분야 도구](../reports/51873074595/summary.md)|[51873074595](https://github.com/hibi89/AXI/actions/runs/51873074595)|
|12-26 09:46|[네 분야 회귀 시험과 표 저장](../reports/51872671384/summary.md)|[51872671384](https://github.com/hibi89/AXI/actions/runs/51872671384)|
|12-26 09:39|[버전별 비용과 단계 복원](../reports/51871972310/summary.md)|[51871972310](https://github.com/hibi89/AXI/actions/runs/51871972310)|
|12-26 09:31|[격리 진단과 복구 시험](../reports/51871014745/summary.md)|[51871014745](https://github.com/hibi89/AXI/actions/runs/51871014745)|
|12-25 18:12|[단일 시험군 수정](../reports/51759617537/summary.md)|[51759617537](https://github.com/hibi89/AXI/actions/runs/51759617537)|

초기 구현 이력은 [권한과 저장소](https://github.com/hibi89/AXI/actions/runs/51758273874), [작업 복구](https://github.com/hibi89/AXI/actions/runs/51759352503), [분야별 도구](https://github.com/hibi89/AXI/actions/runs/51759811268), [작업대](https://github.com/hibi89/AXI/actions/runs/51759959594), [단일 시험군 수정 확인](https://github.com/hibi89/AXI/actions/runs/51760713640)에 남아 있다.
