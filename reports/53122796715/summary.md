# R014 · 첫 해결과 교정 후 등록

[실행](https://github.com/hibi89/IL-LABS-VonNeumann/actions/runs/53122796715) · [소스](https://github.com/hibi89/IL-LABS-VonNeumann/tree/1a9d9cb62d67bdf4aee4063655d5bf8e1b24ff68) · [해석](../../docs/speed/EXTEND.md)

- Windows · [원자료](win32.jsonl) · [집계](win32.json) · job 164501634180 · 4B 실제 호출 20회
- Linux · [원자료](linux.jsonl) · [집계](linux.json) · job 164501634370 · 4B 실제 호출 19회

진단 통과는 15건 일치, 등록은 별도 8건까지 통과, 완전 해결은 최종 20건까지 모두 일치한 계약 수다. 전체 정답률에는 미등록 보류도 포함하고 출력 정답률에서는 제외한다. 호출 수와 모델 시간은 공유한 최초 제안과 재시도를 각 방식의 비용으로 넣었다. 네 방식의 비용을 합치지 않는다.

|OS|구분|방식|진단 통과|등록|완전 해결|정답|오답|보류|전체 정답 %|출력 정답 %|호출|모델 초|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Windows|신규|first|6|6/8|6|120|0|40|75.0|100.0|8|87.80|
|Windows|신규|generic|6|6/8|6|120|0|40|75.0|100.0|10|115.23|
|Windows|신규|previous|6|6/8|6|120|0|40|75.0|100.0|10|115.23|
|Windows|신규|repair|7|7/8|7|140|0|20|87.5|100.0|10|115.23|
|Windows|기존|first|0|0/5|0|0|0|100|0.0|—|5|57.72|
|Windows|기존|generic|1|1/5|1|20|0|80|20.0|100.0|10|137.30|
|Windows|기존|previous|1|1/5|1|20|0|80|20.0|100.0|10|137.30|
|Windows|기존|repair|5|5/5|5|100|0|0|100.0|100.0|10|137.30|
|Windows|전체|first|6|6/13|6|120|0|140|46.2|100.0|13|145.53|
|Windows|전체|generic|7|7/13|7|140|0|120|53.8|100.0|20|252.54|
|Windows|전체|previous|7|7/13|7|140|0|120|53.8|100.0|20|252.54|
|Windows|전체|repair|12|12/13|12|240|0|20|92.3|100.0|20|252.54|
|Linux|신규|first|6|6/8|6|120|0|40|75.0|100.0|8|48.41|
|Linux|신규|generic|6|6/8|6|120|0|40|75.0|100.0|10|63.43|
|Linux|신규|previous|6|6/8|6|120|0|40|75.0|100.0|10|63.43|
|Linux|신규|repair|7|7/8|7|140|0|20|87.5|100.0|10|63.43|
|Linux|기존|first|1|1/5|1|20|0|80|20.0|100.0|5|33.57|
|Linux|기존|generic|1|1/5|1|20|0|80|20.0|100.0|9|64.72|
|Linux|기존|previous|1|1/5|1|20|0|80|20.0|100.0|9|64.72|
|Linux|기존|repair|5|5/5|5|100|0|0|100.0|100.0|9|64.72|
|Linux|전체|first|7|7/13|7|140|0|120|53.8|100.0|13|81.98|
|Linux|전체|generic|7|7/13|7|140|0|120|53.8|100.0|19|128.14|
|Linux|전체|previous|7|7/13|7|140|0|120|53.8|100.0|19|128.14|
|Linux|전체|repair|12|12/13|12|240|0|20|92.3|100.0|19|128.14|

## 업무별 최초 실패와 교정 단계

열의 분수는 등록 후 새 입력 정답 수다. actions는 선택한 후보 출처와 시도한 단계이며 성공 여부는 마지막 열에서 확인한다.

|OS|계약|최초 관찰|5건 후보 재검사|교정 단계|first|generic|previous|repair|
|---|---|---|---|---|---:|---:|---:|---:|
|Windows|parcel|wrong_value|wrong_value|refit|보류|20/20|20/20|20/20|
|Windows|billing|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Windows|packing|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Windows|stock|wrong_length|no_candidate|synthesize|보류|보류|보류|20/20|
|Windows|names|syntax_or_operator|wrong_value|synthesize|보류|보류|보류|20/20|
|Windows|audio|pass|pass|retain|20/20|20/20|20/20|20/20|
|Windows|robot|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Windows|image|pass|pass|retain|20/20|20/20|20/20|20/20|
|Windows|clock|pass|pass|retain|20/20|20/20|20/20|20/20|
|Windows|typography|wrong_value|no_candidate|abstain|보류|보류|보류|보류|
|Windows|tournament|pass|pass|retain|20/20|20/20|20/20|20/20|
|Windows|matrix|pass|pass|retain|20/20|20/20|20/20|20/20|
|Windows|curriculum|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|parcel|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|billing|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Linux|packing|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Linux|stock|wrong_length|no_candidate|synthesize|보류|보류|보류|20/20|
|Linux|names|syntax_or_operator|wrong_value|synthesize|보류|보류|보류|20/20|
|Linux|audio|wrong_value|no_candidate|synthesize|보류|보류|보류|20/20|
|Linux|robot|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|image|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|clock|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|typography|wrong_value|no_candidate|abstain|보류|보류|보류|보류|
|Linux|tournament|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|matrix|pass|pass|retain|20/20|20/20|20/20|20/20|
|Linux|curriculum|pass|pass|retain|20/20|20/20|20/20|20/20|
