# 통신이 끊기기 전 확인할 것

[연구용 ZIP](../../packaging/AXI-aef2b69.zip)과 [현재 인수 조건](ACCEPTANCE.md) · [항목 검색 시험](../../reports/51897613969/summary.md) · [단절 점검 시험](../../reports/51896547495/summary.md)

현재 패키지는 Windows용 Python 3.11과 tkinter가 준비된 PC에서 사용한다. ZIP에 Python, Ollama, 모델 파일은 포함하지 않는다. 모델을 사용하지 않는 계산과 검색은 모델 서버가 없어도 실행할 수 있다.

## 1. 연결 없이 쓸 파일을 준비한다

- ZIP과 검증용 SHA-256, Python 3.11 설치 파일, 이 안내를 PC 외부에도 따로 보관한다. ZIP의 해시는 시험 기록과 대조한다.
- 필요한 자료는 기기에 실제 저장된 UTF-8 TXT나 MD 파일로 준비한다. 동기화 서비스의 바로가기만 남아 있으면 단절 시 읽을 수 없다.
- 생성 답변을 원하면 권한이 있는 로컬 모델과 실행 서버도 미리 준비한다. 모델 ID만 적어 두는 것으로는 충분하지 않다. 모델 파일과 해당 버전의 실행기가 모두 필요하다.
- 작업 중인 .axi에 대한 스냅샷과 별도의 확인값, 최초 검증 자료와 정답 파일을 준비한다. 질문에 쓴 문서와 모델은 스냅샷에 포함되지 않는다.

## 2. 인터넷이 없는 환경을 가정해 시험한다

압축을 푼 새 폴더에서 시작한다. 아래 예시는 준비가 끝난 뒤 외부망을 차단하고 재시작한 환경에서 확인할 항목이다. 클라우드 검증에서 물리 재부팅까지 수행한 것은 아니다.

```powershell
python -I axi.pyz doctor
python -I axi.pyz offline-check
python -I axi.pyz ask --text OFFLINE.md --question "재검증 파일"
python -I axi.pyz ui
```

- doctor의 offline 표시는 앱의 기본 실행 설정이다. 운영체제의 네트워크 차단이나 모델 준비 상태를 증명하지 않는다.
- offline-check에서 BASIC_ONLY가 나오면 기본 작업 5개가 통과했다. 작업대의 오프라인 질문에서 단절 대비 점검을 눌러도 된다. 이 결과에는 모델 준비 여부가 포함되지 않는다.
- 문서 검색에서 EXCERPTS와 원문 위치를 확인한다. 창에서는 오프라인 질문을 선택하고 모델 ID를 비운다.
- 작업대에서 fixtures/settlement.json을 접수하고 실행한 뒤 결과 합계 150을 확인한다. 이 값은 합성 예제에만 해당한다.

한 줄에 한 항목씩 적은 문서는 번호와 대소문자를 구분한다. ‘회의실 1 예약 시간: 11시’와 ‘회의실 11 예약 시간: 09시’를 별도 행으로 적고 ‘회의실 1 예약 시간’으로 조회하면 11시가 나와야 한다. 같은 항목에 13시도 적혀 있으면 원문 두 개를 확인하고 답을 보류한다. 이 동작은 일반 문장의 의미나 자료의 최신성을 검사하지 않는다.

## 3. 모델 사용은 별도로 확인한다

아래 MODEL_ID는 이 PC에 이미 있는 로컬 모델 이름으로 교체한다. 클라우드 중계가 없는 로컬 전용 서버를 사용한다. 확인할 때에는 실제 개인 자료를 넣지 않는다.

```powershell
python -I axi.pyz doctor --model MODEL_ID
python -I axi.pyz offline-check --model MODEL_ID
python -I axi.pyz ask --model MODEL_ID --question "사과가 두 개 있고 세 개를 더 받았다. 합계를 한국어로 말해줘."
python -I axi.pyz ask --model MODEL_ID --text OFFLINE.md --question "재검증 파일은 몇 쌍까지 사용할 수 있나요?"
```

offline-check가 PROBES_PASS를 반환하면 해당 모델로 합성 질문 두 개의 정답과 인용을 확인한 것이다. HOLD이면 basic, reason, generation을 확인한다. unavailable이면 로컬 서버 실행 여부를, local_model_missing_or_ambiguous이면 보유한 모델 이름을, model_pin_mismatch이면 선택한 모델의 버전을 확인한다. answer_or_source_mismatch이면 답의 형식과 인용을 검토한다. 실제 질의에서는 뜻이 맞더라도 지정 형식에서 벗어나면 점검이 보류될 수 있다.

모델 목록에 나타나도 생성에 실패할 수 있다. MODEL_DRAFT, 실제 답의 내용과 인용 원문을 직접 대조한다. 일반 질문은 사과 다섯 개가 맞아야 한다. 문서 질문은 일반 재검증의 새 검사 3~64쌍과 수정 탐색의 합계 48쌍을 구분한다. 근거가 부족하면 실제 인수를 보류한다. 서버가 멈춰도 원문 조회와 정산이 계속되는지 확인한다.

## 4. 복원 가능성을 확인한다

[오프라인 사용법](../../packaging/OFFLINE.md)의 snapshot verify와 restore를 별도의 빈 폴더에서 수행한다. 기존 작업공간을 삭제하지 않는다. 복원 후 새 권한 확인값을 분리 보관한다. 원래 작업과 복원본에서 동일한 외부 효과를 두 번 수행하지 않는다.
