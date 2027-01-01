# R013 · 첫 해결과 교정 후 등록

[실행](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53121354423) · [소스](https://github.com/hibi89/IL-LABS-VonNeumann/tree/b950f165ba8bce9017aa0c49c75655dfac0300cd) · [해석](../../docs/speed/SELF_REPAIR.md)

- Linux · [원자료](linux.jsonl) · [집계](linux.json) · job 164497117005 · 4B 실제 호출 27회
- Windows · [원자료](win32.jsonl) · [집계](win32.json) · job 164497117271 · 4B 실제 호출 27회

진단 통과는 5건 일치, 등록은 별도 6건까지 통과, 완전 해결은 최종 12건까지 모두 일치한 계약 수다. 전체 정답률에는 미등록 보류도 포함하고 출력 정답률에서는 제외한다. 호출 수와 모델 시간은 공유한 최초 제안과 재시도을 각 방식의 비용으로 넣었다. 세 방식의 비용을 합치지 않는다.

|OS|구분|방식|진단 통과|등록|완전 해결|정답|오답|보류|전체 정답 %|출력 정답 %|호출|모델 초|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Linux|신규|first|2|2/4|2|24|0|24|50.0|100.0|4|35.67|
|Linux|신규|generic|3|3/4|3|36|0|12|75.0|100.0|6|61.73|
|Linux|신규|repair|4|3/4|3|36|0|12|75.0|100.0|6|61.73|
|Linux|기존|first|3|3/12|3|36|0|108|25.0|100.0|12|123.64|
|Linux|기존|generic|4|4/12|4|48|0|96|33.3|100.0|21|230.26|
|Linux|기존|repair|9|9/12|9|108|0|36|75.0|100.0|21|230.26|
|Linux|전체|first|5|5/16|5|60|0|132|31.3|100.0|16|159.31|
|Linux|전체|generic|7|7/16|7|84|0|108|43.8|100.0|27|291.99|
|Linux|전체|repair|13|12/16|12|144|0|48|75.0|100.0|27|291.99|
|Windows|신규|first|2|2/4|2|24|0|24|50.0|100.0|4|43.57|
|Windows|신규|generic|2|2/4|2|24|0|24|50.0|100.0|6|72.68|
|Windows|신규|repair|4|3/4|3|36|0|12|75.0|100.0|6|72.68|
|Windows|기존|first|3|2/12|2|24|0|120|16.7|100.0|12|151.84|
|Windows|기존|generic|5|4/12|4|48|0|96|33.3|100.0|21|271.47|
|Windows|기존|repair|10|9/12|9|108|0|36|75.0|100.0|21|271.47|
|Windows|전체|first|5|4/16|4|48|0|144|25.0|100.0|16|195.41|
|Windows|전체|generic|7|6/16|6|72|0|120|37.5|100.0|27|344.15|
|Windows|전체|repair|14|12/16|12|144|0|48|75.0|100.0|27|344.15|

## 업무별 최초 실패와 교정 단계

열의 분수는 등록 후 새 입력 정답 수다. actions는 선택한 후보 출처와 시도한 단계이며 성공 여부는 마지막 열에서 확인한다.

|OS|계약|최초 관찰|교정 단계|first|generic|repair|
|---|---|---|---|---:|---:|---:|
|Linux|parcel|pass|first|12/12|12/12|12/12|
|Linux|labels|indent|compose|보류|보류|12/12|
|Linux|stock|wrong_length|unresolved|보류|보류|보류|
|Linux|alarm|pass|first|12/12|12/12|12/12|
|Linux|billing|wrong_value|unresolved|보류|보류|보류|
|Linux|shorts|wrong_value|compose|보류|보류|12/12|
|Linux|changes|syntax_or_operator|compose|보류|보류|12/12|
|Linux|packing|wrong_value|unresolved|보류|보류|보류|
|Linux|alerts|indent|generic|보류|12/12|12/12|
|Linux|discount|pass|first|12/12|12/12|12/12|
|Linux|readings|wrong_value|compose|보류|보류|12/12|
|Linux|prefix|syntax_or_operator|compose|보류|보류|12/12|
|Linux|returns|pass|first|12/12|12/12|12/12|
|Linux|slots|execution|generic|보류|12/12|12/12|
|Linux|queue|pass|first|12/12|12/12|12/12|
|Linux|names|syntax_or_operator|compose|보류|보류|보류|
|Windows|parcel|pass|first|보류|보류|보류|
|Windows|labels|indent|compose|보류|보류|12/12|
|Windows|stock|wrong_length|generic|보류|12/12|12/12|
|Windows|alarm|pass|first|12/12|12/12|12/12|
|Windows|billing|wrong_value|unresolved|보류|보류|보류|
|Windows|shorts|wrong_value|compose|보류|보류|12/12|
|Windows|changes|syntax_or_operator|compose|보류|보류|12/12|
|Windows|packing|wrong_value|unresolved|보류|보류|보류|
|Windows|alerts|indent|generic|보류|12/12|12/12|
|Windows|discount|pass|first|12/12|12/12|12/12|
|Windows|readings|wrong_value|compose|보류|보류|12/12|
|Windows|prefix|syntax_or_operator|compose|보류|보류|12/12|
|Windows|returns|pass|first|12/12|12/12|12/12|
|Windows|slots|execution|compose|보류|보류|12/12|
|Windows|queue|pass|first|12/12|12/12|12/12|
|Windows|names|syntax_or_operator|compose|보류|보류|보류|
