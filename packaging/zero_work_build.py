"""Build AX ZERO free-form work tools using the existing offline arithmetic edition."""
from pathlib import Path
import argparse
import json
import hashlib
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"packaging")]
import zero_build as old
from axi.zero_work import TITLES,VERSION,OPS,LINKS
from axi.zero_work_schema import REASONS
from axi.zero_work_read import language
from axi.zero_order_read import language as order_language
from axi.zero_order import REASONS as ORDER_REASONS, LABELS
from axi.zero_match import REASONS as MATCH_REASONS
from axi.zero_policy_read import language as policy_language
from axi.zero_policy import REASONS as POLICY_REASONS
from axi.zero_match_read import language as match_language

FILES=("zero_work","zero_work_model","zero_work_schema","zero_work_read","zero_work_learn","zero_work_plan","zero_work_batch","zero_work_prose","zero_order","zero_order_read","zero_match","zero_match_read","zero_policy","zero_policy_read")
WEB=Path(__file__).parent/"zero_work"
VERSION_NAME="1.7"


def web_engine():
    sequence=dict(**order_language(),reasons=ORDER_REASONS,labels=LABELS)
    matching=dict(**match_language(),reasons=MATCH_REASONS)
    policy=dict(**policy_language(),reasons=POLICY_REASONS)
    raw=json.dumps(dict(policy=policy,matching=matching,sequence=sequence,version=VERSION,language=language(),titles=TITLES,links=LINKS,ops=OPS,reasons=REASONS),
                   ensure_ascii=False,sort_keys=True,separators=(",",":"))
    code=old.text(WEB/"work.js").replace("  // EMBED_ORDER",old.text(WEB/"order.js")+"\n"+old.text(WEB/"match.js")+"\n"+old.text(WEB/"policy.js"))
    body="const AX_WORK="+raw+";\n"+code+"\n"
    assert "</script" not in body.lower()
    return body

def browser():
    legacy=old.browser().decode("utf8")
    examples=json.loads(old.text(WEB/"examples.json"))
    script=web_engine()+"const WORK_EXAMPLES="+json.dumps(examples,ensure_ascii=False)+";\n"+old.text(WEB/"view.js")
    assert "</script" not in script.lower()
    html=legacy.replace("</style>",old.text(WEB/"work.css")+"\n</style>",1)
    html=html.replace("<main>",old.text(WEB/"main.html")+'\n<main id="classic" hidden>',1)
    html=html.replace("</body>","<script>\n"+script+"\n</script>\n</body>",1)
    html=html.replace("AX ZERO · 오프라인 반례 검산","AX ZERO 1.7 · 자연어 업무와 반례 검산",1)
    html=html.replace("/ &nbsp; AX ZERO 1.2</span>","/ &nbsp; AX ZERO 1.7</span>")
    assert html.count('id="workMain"')==1 and html.count("</script>")==3
    return html.encode("utf8")


def bundle():
    sources={"axi/"+name+".py":old.text(ROOT/"src"/"axi"/(name+".py")).encode()
             for name in old.FILES+FILES}
    sources["__main__.py"]=b"""import sys
if sys.argv[1:2]==["work"]:
    from axi.zero_work import main
    raise SystemExit(main(sys.argv[2:]))
from axi.zero import main
raise SystemExit(main())
"""
    items={"AX-ZERO.html":browser(),"AX-ZERO.pyz":old.archive(sources),
           "AX-ZERO.cmd":old.text(old.WEB/"start.cmd").replace("\n","\r\n").encode("ascii"),
           "START.md":old.text(WEB/"START.md").encode(),
           "CALCULATIONS.md":old.text(old.WEB/"START.md").encode()}
    items["SHA256SUMS.txt"]="".join(hashlib.sha256(data).hexdigest()+"  "+name+"\n"
                                   for name,data in sorted(items.items())).encode()
    return old.archive(items)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("target",type=Path)
    args=parser.parse_args()
    with args.target.open("xb") as handle:
        handle.write(bundle())
