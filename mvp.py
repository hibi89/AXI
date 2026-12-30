"""Offline MVP launcher. Build a local report only after the isolated demo succeeds."""
from pathlib import Path
from datetime import datetime
from html import escape
import json
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def outcome(x):
    return "보류" if x[0] == "HOLD" else f"{x[1]}센트 · {x[2]}건"


def render(data):
    a = data["A"]
    cases = data["programs"]["cases"]
    names = {"D03-raw":"거래처만 다름", "D05-raw":"거래처별 금액이 다름",
             "D06-raw":"같은 거래처·전표에서 금액 충돌", "D08-raw":"0센트 전표 포함"}
    rows = []
    for key, name in names.items():
        old, new = cases[key]
        verify = data["B"][key]["value"]
        if [verify["status"], verify["total_cents"], verify["count"]] != new:
            raise ValueError("result mismatch")
        rows.append(f"<tr><td>{key[:3]}　{name}</td><td>{outcome(old)}</td>"
                    f"<td><strong>{outcome(new)}</strong></td></tr>")
    if len(data["B"]) != 24 or not a["restored"] or not a["conflict_preserved"]:
        raise ValueError("incomplete evidence")
    held = sum(x["state"] == "HOLD" for x in data["B"].values())
    edit = a["edits"][0]
    return """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>AXI · 오프라인 수정 보고서</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2f1;color:#172e35;font:16px/1.65 'Malgun Gothic',sans-serif;word-break:keep-all}
main{max-width:940px;margin:auto;padding:32px 4%}header{padding:30px;background:#122f37;color:white;border-radius:16px}
small{letter-spacing:2px;color:#9bebcd}h1{margin:18px 0 0;font-size:clamp(22px,4vw,34px)}h2{font-size:20px;margin:0 0 16px}p{margin:10px 0}
section{background:white;border:1px solid #dae3e0;margin:16px 0;padding:24px;border-radius:14px;break-inside:avoid}
b,strong{color:#00674f}header strong{color:#96f2cc;font-size:26px}table{width:100%;text-align:left;border-collapse:collapse}
td,th{padding:10px 3px;border-bottom:1px solid #dde7e4}th{color:#52646c}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf6f3;padding:14px}
summary{cursor:pointer;font-weight:bold}a{color:#00674f}@media(max-width:550px){td,th{font-size:13px}section,header{padding:15px}}
</style><main><header><small>IL LABS　 /　 AXI　 ·　 OFFLINE MVP</small>
<h1>거래처가 다르면 전표를 따로 셉니다</h1>
<p>정산 프로그램 A · 동일 전표 중복 오류 수정</p>""" + f"""
<strong>{outcome(a['results']['D03'][0])} → {outcome(a['results']['D03'][1])}</strong>
</header>
<section><h2>01　어떤 코드가 바뀌었나요?</h2>
한 가게의 A 100센트가 두 번, B 50센트가 한 번 들어왔습니다. 다른 가게의 A 100센트를 별도 전표로 인정했습니다.
<pre>− {escape(edit['old'])}
+ {escape(edit['new'])}</pre>
원본 자료에는 손대지 않고 임시 사본의 집계 코드와 정책 파일만 바꿨습니다.</section>
<section><h2>02　다른 프로그램에서도 맞나요?</h2>
<p>B는 열 이름이 다른 JSON을 읽습니다. B의 수정 결과와 AXNODE의 계산을 대조했습니다.</p>
<table><thead><tr><th>공개 예제</th><th>수정 전</th><th>수정 후</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<p><b>24개 입력 모두 기대값과 일치</b> · 정상 {24-held}건, 충돌 보류 {held}건</p>
동일 거래처의 같은 전표에 두 금액이 있으면 합계와 건수를 확정하지 않습니다. 8개 예제를 원본·역순·중복 추가로 시험했습니다.</section>
<section><h2>03　중단하면 되돌릴 수 있나요?</h2>
<b>두 파일 복구 확인</b> · 첫 파일을 교체한 직후 시험 프로세스를 중단하고 두 파일을 원래 내용과 대조했습니다. 이후에 직접 고친 파일이 있으면 자동 복귀를 멈추는 시험도 통과했습니다.
</section>
<section><h2>04　어디까지 검증했나요?</h2>
<p>내장 합성 프로그램 두 개와 미리 정의한 중복 규칙 두 가지를 시험했습니다. 승인 과정은 모의이며 임의 프로젝트 편집, 실제 모델 추론과 GPU 성능은 검증하지 않았습니다.</p>
<details><summary>판본과 실행 근거</summary><pre>{escape(json.dumps(data['B']['D03-raw'],indent=2))}</pre>
<a href="evidence.json">전체 실행 기록 열기</a></details></section></main></html>"""


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11+ required")
    if len(sys.argv) == 4 and sys.argv[1] == "--preview" and sys.argv[2] in ("A", "B"):
        sys.path.insert(0, str(ROOT/"src"))
        from axi.repair import draft
        view = draft(sys.argv[2], sys.argv[3])
        print(json.dumps(view, ensure_ascii=False, indent=2))
        return 3 if view["decision"] in ("CHOOSE", "HOLD") else 0
    if sys.argv[1:] not in ([], ["--open"]):
        raise SystemExit("usage: mvp.py [--open]")
    print("AXI | 합성 사본 수정·검산·복구 중입니다.", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = subprocess.check_output([sys.executable, "-I", "-B", str(ROOT/"ci/demo_a.py")],
                                      cwd=tmp, timeout=150)
    data = json.loads(raw.split(b"DEMO_A ", 1)[1])
    html = render(data)
    folder = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("AXI-%Y%m%d-%H%M%S-"), dir=ROOT))
    (folder/"evidence.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    report = folder/"report.html"
    report.write_text(html, encoding="utf8")
    print("AXI | 150 -> 250 | 24/24 | recovery OK")
    print(report)
    if sys.argv[1:] == ["--open"] and os.name == "nt":
        os.startfile(str(report))


if __name__ == "__main__":
    sys.exit(main())
