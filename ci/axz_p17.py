"""Read-only offline evidence page for one completed synthetic review."""
from contextlib import closing
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from axz_p13 import dataset, execute, expected, SOURCE, TARGET
from axz_p15 import fixed
from axz_p16 import create, resolve
from axi.task import digest


def check_copy(db,view):
    with closing(sqlite3.connect(db)) as con:
        raw,stage,content = con.execute("SELECT spec,state,content FROM reviews WHERE job=?",
                                        (view["job"],)).fetchone()
    assert json.loads(raw)==fixed()
    assert stage=="COPY" and content==TARGET
    cases = dataset()
    before,after = [execute(s,cases) for s in (SOURCE,content)]
    wanted = [expected(r) for r in cases]
    assert len(before)==len(after)==len(wanted)==128 and wanted==after
    bad = [i for i,y in enumerate(wanted) if before[i]!=y]
    assert len(bad)==64
    return dict(job=view["job"],request=fixed()["request"],diff=view["patch"],
                witness=cases[bad[0]],before=before[bad[0]],after=after[bad[0]],
                tested=len(cases),repaired=len(bad),review=view["ticket"],
                output=digest(after),original=digest(SOURCE),copy=digest(content))


def render(e):
    rows = "".join("<tr>"+"".join("<td>"+escape(str(r[k]))+"</td>" for k in ("업체","증빙","금액"))+"</tr>" for r in e["witness"])
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>AXI · 사본 검토 기록</title><style>
*{{box-sizing:border-box}}body{{max-width:850px;margin:auto;padding:32px 5%;color:#122d34;background:#f6f7f3;font:16px/1.65 system-ui,sans-serif;word-break:keep-all}}
header,footer{{color:#42605f;font-size:14px}}header{{border-bottom:2px solid #163b40;padding-bottom:12px}}
b{{color:#006857}}h1{{font-size:clamp(24px,4vw,36px);line-height:1.3}}h2{{font-size:19px}}
section{{background:white;border:1px solid #d3dfdb;border-radius:12px;padding:18px;margin:16px 0}}
pre,code{{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all;font-size:13px}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:5px;text-align:left;border-bottom:1px solid #dde6e4}}
td:last-child,th:last-child{{text-align:right}}summary{{cursor:pointer;color:#075b53}}
</style><header>AXI　/　합성 프로젝트 B　·　오프라인 검토 기록</header>
<main><h1>{escape(e["request"])}</h1>
<p><b>사본 저장 완료</b>　원본은 그대로입니다.</p>
<p>사본 저장 뒤에 취소 요청이 도착했습니다. 이미 저장한 사본은 삭제되지 않았습니다.</p>
<section><h2>수정 전 오답 {e["repaired"]}건 → 수정 후 0건</h2>
<p>전체 {e["tested"]}건을 다시 실행했습니다. 기존 정상 {e["tested"]-e["repaired"]}건도 모두 일치했습니다.</p>
<details open><summary>변경 내용 보기</summary><pre>{escape(e["diff"])}</pre></details></section>
<section><h2>실패를 재현한 입력 한 건</h2>
<table><thead><tr><th>업체</th><th>증빙</th><th>금액</th></tr></thead><tbody>{rows}</tbody></table>
<p>수정 전 {escape(e["before"][0])} → 수정 후 {escape(e["after"][0])} · 합계 {e["after"][1]} · {e["after"][2]}건</p>
<p>업체가 다르면 같은 증빙 번호를 따로 계산합니다. 같은 업체의 동일한 중복은 한 번만 셉니다.</p></section>
<section><h2>재시작과 복구</h2><p>검토함을 다시 열어 저장한 사본 하나를 확인했습니다. 원본에 반영하지 않아 원본 복구는 필요하지 않았습니다.</p>
<details><summary>작업 ID와 검증 지문</summary><pre>{escape(json.dumps({k:e[k] for k in ("job","review","output","original","copy")},indent=2))}</pre></details></section></main>
<footer>고정 합성 함수 한 쌍과 모의 승인으로 시험했습니다. 실모델과 실제 사용자 파일은 사용하지 않았습니다.</footer></html>"""


class Audit(HTMLParser):
    def handle_starttag(self,tag,attrs):
        assert tag not in ("script","iframe","img","object","link","form","button")
        assert not any(k.startswith("on") or k in ("href","src") for k,v in attrs)


def run():
    with TemporaryDirectory() as tmp:
        db = Path(tmp)/"reviews.sqlite"
        view = create(db,fixed())
        def apply(action):
            return resolve(db,view["job"],view["ticket"],action)
        assert apply("approve")==dict(result="COMMITTED",state="COPY")
        assert apply("approve")==dict(result="REPEAT",state="COPY")
        assert apply("cancel")==dict(result="CONFLICT",state="COPY")
        evidence = check_copy(db,view)
        html = render(evidence)
        for page in (html,render(dict(evidence,request="<script>x</script>"))):
            parser = Audit()
            parser.feed(page)
            parser.close()
        assert "64건" in html and "128건" in html and view["job"] in html
        print("LAB_RESULT "+json.dumps(dict(method="review_page",tested=128,
              missed=0,page=html,evidence=evidence),sort_keys=True))
