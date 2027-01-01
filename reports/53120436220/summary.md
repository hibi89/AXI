# R012 · 첫 해결과 교정 후 등록

[실행](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53120436220) · [소스](https://github.com/hibi89/IL-LABS-VonNeumann/tree/935abaa63307dc18c7773721f6fbd0827202f1ee) · [해석](../../docs/speed/SELF_REPAIR.md)

- Windows · [원자료](win32.jsonl) · [집계](win32.json) · job 164494226872 · 4B 실제 호출 29회
- Linux · [원자료](linux.jsonl) · [집계](linux.json) · job 164494227207 · 4B 실제 호출 29회

진단 통과는 5건 일치, 등록은 별도 6건까지 통과, 완전 해결은 최종 12건까지 모두 일치한 계약 수다. 전체 정답률에는 미등록 보류도 포함하고 출력 정답률에서는 제외한다. 호출 수와 모델 시간은 공유한 최초 제안을 각 방식의 비용으로 넣었다. 세 방식의 비용을 합치지 않는다.

|OS|구분|방식|진단 통과|등록|완전 해결|정답|오답|보류|전체 정답 %|출력 정답 %|호출|모델 초|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Windows|신규|first|1|1/8|1|12|0|84|12.5|100.0|8|103.07|
|Windows|신규|generic|2|2/8|2|24|0|72|25.0|100.0|15|193.75|
|Windows|신규|repair|2|2/8|2|24|0|72|25.0|100.0|14|183.80|
|Windows|기존|first|2|1/4|1|12|0|36|25.0|100.0|4|48.80|
|Windows|기존|generic|3|2/4|2|24|0|24|50.0|100.0|6|77.46|
|Windows|기존|repair|2|1/4|1|12|0|36|25.0|100.0|6|78.99|
|Windows|전체|first|3|2/12|2|24|0|120|16.7|100.0|12|151.87|
|Windows|전체|generic|5|4/12|4|48|0|96|33.3|100.0|21|271.21|
|Windows|전체|repair|4|3/12|3|36|0|108|25.0|100.0|20|262.79|
|Linux|신규|first|1|1/8|1|12|0|84|12.5|100.0|8|69.97|
|Linux|신규|generic|2|2/8|2|24|0|72|25.0|100.0|15|124.74|
|Linux|신규|repair|2|2/8|2|24|0|72|25.0|100.0|14|116.99|
|Linux|기존|first|2|2/4|2|24|0|24|50.0|100.0|4|27.19|
|Linux|기존|generic|2|2/4|2|24|0|24|50.0|100.0|6|42.87|
|Linux|기존|repair|2|2/4|2|24|0|24|50.0|100.0|6|41.83|
|Linux|전체|first|3|3/12|3|36|0|108|25.0|100.0|12|97.16|
|Linux|전체|generic|4|4/12|4|48|0|96|33.3|100.0|21|167.61|
|Linux|전체|repair|4|4/12|4|48|0|96|33.3|100.0|20|158.82|

## 업무별 최초 실패와 교정 단계

열의 분수는 등록 후 새 입력 정답 수다. actions는 시도한 단계이며 성공 여부는 마지막 열에서 확인한다.

|OS|계약|최초 관찰|교정 단계|first|generic|repair|
|---|---|---|---|---:|---:|---:|
|Windows|parcel|pass|—|보류|보류|보류|
|Windows|labels|indent|trim, targeted_retry|보류|보류|보류|
|Windows|stock|wrong_length|targeted_retry|보류|12/12|보류|
|Windows|alarm|pass|—|12/12|12/12|12/12|
|Windows|billing|wrong_value|targeted_retry|보류|보류|보류|
|Windows|shorts|wrong_value|targeted_retry|보류|보류|보류|
|Windows|changes|syntax_or_operator|targeted_retry|보류|보류|보류|
|Windows|packing|wrong_value|targeted_retry|보류|보류|보류|
|Windows|alerts|indent|trim|보류|12/12|12/12|
|Windows|discount|pass|—|12/12|12/12|12/12|
|Windows|readings|wrong_value|targeted_retry|보류|보류|보류|
|Windows|prefix|syntax_or_operator|targeted_retry|보류|보류|보류|
|Linux|parcel|pass|—|12/12|12/12|12/12|
|Linux|labels|indent|trim, targeted_retry|보류|보류|보류|
|Linux|stock|wrong_length|targeted_retry|보류|보류|보류|
|Linux|alarm|pass|—|12/12|12/12|12/12|
|Linux|billing|wrong_value|targeted_retry|보류|보류|보류|
|Linux|shorts|wrong_value|targeted_retry|보류|보류|보류|
|Linux|changes|syntax_or_operator|targeted_retry|보류|보류|보류|
|Linux|packing|wrong_value|targeted_retry|보류|보류|보류|
|Linux|alerts|indent|trim|보류|12/12|12/12|
|Linux|discount|pass|—|12/12|12/12|12/12|
|Linux|readings|wrong_value|targeted_retry|보류|보류|보류|
|Linux|prefix|syntax_or_operator|targeted_retry|보류|보류|보류|
