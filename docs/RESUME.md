# AXI 개발 인계 · 2026-12-26 저녁

**20:10 시점 기록이다. 이후 개발을 재개했다.** [현재 상태](../STATUS.md)와 [이후 검증 ZIP](../packaging/AXI-1588002.zip)을 우선한다. 소유자가 다시 개발을 요청하면 [다음 작업 R1~R4](NEXT_STEPS.md)부터 시작한다. 이 문서는 이전의 자동 계속 진행 문구보다 최신이다. 브랜치는 [dev/axi-v1](https://github.com/hibi89/AXI/tree/dev/axi-v1)이다. main 병합과 정식 출시는 하지 않았다.

[단계별 계획](NEXT_STEPS.md) · [실험 색인](EXPERIMENT_INDEX.md) · [진척 원문](../STATUS.md) · [설계](FINAL_BLUEPRINT.md) · [클라우드 절차](CLOUD_RUNBOOK.md)

## 무엇을 어디서 이어갈까

|구분|고정 지점|상태|
|---|---|---|
|최근 검증된 연구용 ZIP|[AXI-314404f.zip](../packaging/AXI-314404f.zip) · [패키지 시험](../reports/51937094363/summary.md)|상한을 직접 알려 주는 재교육까지 포함. Windows Server 2022에서 441건 통과·1건 생략, Ubuntu 24.04에서 388건 통과·54건 생략|
|마지막 기능 변경|[a0525b2](https://github.com/hibi89/AXI/commit/a0525b25c32be0280d412744f761c3ac86dece79) · [소스 검사](https://github.com/hibi89/AXI/actions/runs/51938532709)|반례 고정 기능이 추가된 소스. [전체 검사](../reports/51938532709/summary.md)는 Windows에서 1건 오류, Ubuntu에서 오류 0건. 위 ZIP에 포함되지 않았다.|
|발견된 문제|[25건 재현](../reports/51938330662/summary.md)|첫 검증 때 걸러낸 예외를 다음 검증에서 빼면 같은 오답 규칙이 다시 승인될 수 있다.|
|최우선 잔여 작업|[규칙 재교육과 복귀](NEXT_STEPS.md) · [시험 조건](REJECTED_LESSON_V1.md)|Windows 동시 재접수 오류 수정, 새 ZIP 생성, 고정 전후 25건씩 비교, 명령행·화면·사본 검증 후 인계 링크 갱신|

- 기존 ZIP의 소스는 `314404f0688dd8d38a3e818a5d7e395114cbb717`, 패키지와 시험은 `efa08640e562361bbf62d98c6b4c9c2236352c0b`다.
- 기존 ZIP의 SHA-256은 `81cd3a865ac2d109753982e7dd254170aae4299273c340a5c77472319883e632`다. 이후 문서 커밋으로 브랜치 HEAD가 바뀌어도 이 파일의 코드 기준은 바뀌지 않는다.
- **현재 ZIP 사용 시** 이전에 틀린 입력과 올바른 정답을 별도로 보관하고 새 버전에서도 다시 검증한다. 기본 질문 네 개만 맞았다는 이유로 승격하지 않는다. 마지막 소스의 반례 고정도 사용자가 정답을 확인해 선택하는 기능이다.

## 지금까지 만든 것

|영역|작동을 확인한 범위|남은 한계|
|---|---|---|
|AXI 실행기|[명세·원장](../reports/51884942547/summary.md), [중단·복구](../reports/51881524055/summary.md), [작업대](../reports/51888455513/summary.md)에서 결과와 이력을 추적한다.|실제 장기 업무와 일반 생성 코드의 격리 인수는 남아 있다.|
|AX ZERO|[예시로 규칙 찾기](../reports/51927033111/summary.md), [구분 질문 선택](../reports/51933588249/summary.md), [추가 사례 검증](../reports/51935390775/summary.md)과 상한 지정이 가능하다.|제한된 산술 식 범위다. 알려지지 않은 예외나 범용 학습 능력을 입증하지 않았다.|
|AXNODE|[섹터 읽기](../reports/51918028459/summary.md), [실행 전 승인 대조](../reports/51906594146/summary.md), [변경된 종속 경로 재계산](../reports/51909893339/summary.md)을 검사했다.|원형 실행기와 모든 확장 규격의 호환은 미확인이다.|
|분야별 도구|[정산](../reports/51875724721/summary.md), [표와 Python 검토](../reports/51887530092/summary.md), [연구 출처](../reports/51885339595/summary.md), [업무 이벤트](../reports/51886250474/summary.md)에 공개 합성 시험이 있다.|실제 사용자 업무와 독립 미지 과제의 성적은 별도다.|
|로컬 모델|[모델 고정](../reports/51877577274/summary.md), [동시 요청](../reports/51923951224/summary.md), [전송 중단](../reports/51911194685/summary.md), [미실행 집계](../reports/51924940884/summary.md)를 모의 환경에서 확인했다.|실제 모델의 한국어 품질과 B0~B5 비교를 통과한 상태가 아니다.|
|오프라인 이동|[개인용 휴대 폴더](../reports/51931241537/summary.md)와 [Windows 실행기 세 대의 사본 복원](../reports/51932305015/summary.md)을 확인했다.|세 실행기에서 런타임을 각각 만들었다. 물리 USB로 모델까지 옮긴 시험과 휴대폰 연동은 남아 있다.|

### 결과를 읽는 법

상한을 명시한 [합성 56과제](../reports/51937094464/summary.md)에서 기존 방식은 전부 보류했다. 새 방식은 네 가지 합계 식과 제공된 상한으로 새 입력 168건을 맞혔다. 모델 호출은 0회였다. 상한을 모르는 [선별 반례 25건](../reports/51938330662/summary.md)에서는 재교육 후 같은 잘못을 되풀이했다. 두 실험의 정보와 평가 대상이 다르다.

## 연구용 ZIP을 다시 확인하는 방법

허가된 별도 환경의 빈 폴더에서 [실행 안내](../packaging/OFFLINE.md)를 따른다. 위 ZIP에는 Python 런타임과 모델 가중치가 없다. Python 3.11과 Windows 화면용 Tk를 먼저 준비해야 한다. 이 절차는 사용자 노트북에서 실행하라는 지시가 아니다.

```powershell
python -I -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('AXI-314404f.zip').read_bytes()).hexdigest())"
```

해시가 위 값과 같으면 새 폴더에 풀고 그 폴더에서 실행한다.

```powershell
python -I axi.pyz doctor
python -I axi.pyz ui
```

자동 선택을 켜고 모델 ID를 비운 뒤 `fixtures/settlement.json`을 열어 실행한다. 중복 제거 후 합계 150을 확인한다. 자료를 옮길 때는 [휴대 폴더 준비](offline/PORTABLE.md)와 [복원 절차](COLD_RESTORE.md)를 먼저 대조한다. 원본을 덮어쓰지 않는다.

## 최종 목표와 미확인 조건

Windows 11 Pro, GTX 1050 Ti 4GB, RAM 16GB에서 외부 서비스가 중단돼도 개인 업무를 처리하는 독립 에이전트가 목표다. [오프라인 기본 인수](offline/ACCEPTANCE.md)와 [S01~S20 및 G1~G7](NEXT_STEPS.md)을 별도로 판단한다. 실제 로컬 모델, 목표 GPU·장시간 구동, 외부망 차단 후 재부팅, 물리 USB·모바일, 독립 기술·연구 감사 및 분야별 고성능 모델 비교는 아직 완료되지 않았다. 공식 완성률이나 확정 남은 시간은 산정하지 않았다.
