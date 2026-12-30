# AXI 오프라인 검토기 · 연구용 2026-12-30

[실험용 파일 하나](../reports/52731637713/axi-review.pyz)와 **Python 3.11**로 합성 예제를 실행할 수 있다. Windows 명령 프롬프트나 POSIX 셸에서 파일이 있는 폴더로 이동한다. 모델, 계정, 네트워크 연결이나 추가 패키지를 요구하지 않는다. Python과 모델을 내장한 독립형 Windows 실행 파일은 아니다.

```sh
python -I -B axi-review.pyz --demo
```

같은 번호를 쓴 두 업체를 분리하면 정산이 1건·100에서 2건·200으로 바뀐다. 금액 단위는 센트다. 시간 구간 예제는 시작점을 빼고 끝점을 포함해 3건이다. 이 명령은 내장 예제만 검사한다.

## 자신의 검토 입력을 만드는 방법

아래 명령은 지정한 파일을 새로 쓰므로 비어 있는 폴더에서 사용한다. 예제 외의 파일은 자동으로 읽지 않는다. 표준 입력을 쓰는 방식이므로 Windows에서는 명령 프롬프트(cmd.exe) 기준이다.

```sh
python -I -B axi-review.pyz --example settlement > settlement.json
python -I -B axi-review.pyz < settlement.json
python -I -B axi-review.pyz --example window > window.json
python -I -B axi-review.pyz < window.json
```

- [정산 요청](AXI_REVIEW_TRIAL.md)은 지정된 세 가지 함수 구조에서 변경 전후와 코드 차이를 보여 준다. 제출 코드를 실행하지 않으며 입력 원문이 출력에 포함될 수 있어 공개 로그에 실제 자료를 복사하지 않는다.
- [시간 구간 요청](AXI_WINDOW_TRIAL.md)은 정해진 한국어 문형에서만 동작한다. 경계가 빠지면 예시로 되묻는다.
- 두 설명서의 단독 도구와 입력은 같다. 통합 파일은 응답을 `result`에 넣는다. 질문 참조는 `result.reference`다. 가장 바깥 `status`가 REVIEW 또는 NO_CHANGE이면 종료 코드 0, CHOOSE 또는 HOLD이면 3이다. 수정 후에도 금액 충돌이 남으면 HOLD로 안내하며 수정안은 숨긴다.
- 사본 검토용이다. 원본 변경, 승인, 영구 기억, 임의 프로젝트 수정이나 일반 대화는 지원하지 않는다. 실제 USB·폰·목표 GPU는 미검증이다.

## 빌드와 검증

개발 브랜치의 루트에서 `python -I -B ci/build_axi_kit.py`를 실행한다. 기존 axi-review.pyz는 덮어쓰지 않는다. 파일 크기 26,180바이트와 아래 SHA-256을 비교한다. Windows에서는 `Get-FileHash .\axi-review.pyz -Algorithm SHA256`로 확인할 수 있다.

```text
353a8de9742cab35ce5387d0b2e3a3e9b14378602c34e66613e7b0ecb688ebe4
```

[충돌 상태 회귀](../reports/52731449292/summary.md) · [실행 파일 재현](../reports/52731637713/summary.md). 공개 합성 입력만으로 검증했고 서명된 배포물이 아니다.
