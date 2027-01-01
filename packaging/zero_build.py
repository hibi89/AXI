"""Build the self-contained browser tool and Python zipapp without downloading anything."""
import argparse
import base64
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.zero import EXAMPLES, REASONS
from axi.zero_lang import GRAMMAR
from axi.zero_counts import RULES
from axi.zero_process import RULES as PROCESSES
from axi.zero_induce import pool

WEB=ROOT/"packaging"/"zero"
FILES=("__init__","zero","zero_engine","zero_counts","zero_process","zero_active","zero_induce","zero_lang","zero_lab","zero_desktop","expression","task","model")


def text(path):
    return path.read_text(encoding="utf8").replace("\r\n","\n")


def browser():
    demo=json.loads(text(WEB/"replay.json"))
    data=json.dumps(dict(**GRAMMAR,examples=EXAMPLES,reasons=REASONS,rules={**RULES,**PROCESSES},replay=demo,pool={str(n):pool(n) for n in (2,3)}),ensure_ascii=False,sort_keys=True)
    assert "</script" not in data.lower()
    core="const AX_DATA="+data+";\n"+text(WEB/"active.js")+"\n"+text(WEB/"process.js")+"\n"+text(WEB/"counts.js")+"\n"+text(WEB/"engine.js")+"\n"+text(WEB/"lab.js")
    html=text(WEB/"page.html").replace("/* ENGINE */",core).replace("/* VIEW */",text(WEB/"view.js"))
    assert "/* ENGINE */" not in html and html.count("</script>")==2
    return html.encode()


def archive(files,compression=zipfile.ZIP_DEFLATED):
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,"w") as out:
        for name,body in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(2027,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            out.writestr(info,body,compress_type=compression,compresslevel=9 if compression else None)
    return buffer.getvalue()


def bundle():
    sources={"axi/"+name+".py":text(ROOT/"src"/"axi"/(name+".py")).encode() for name in FILES}
    sources["__main__.py"]=b"from axi.zero import main\nraise SystemExit(main())\n"
    pyz=archive(sources)
    cmd=text(WEB/"start.cmd").replace("\n","\r\n").encode("ascii")
    guide=text(WEB/"START.md").encode()
    items={"AX-ZERO.html":browser(),"AX-ZERO.pyz":pyz,"AX-ZERO.cmd":cmd,"START.md":guide}
    items["SHA256SUMS.txt"]="".join(hashlib.sha256(data).hexdigest()+"  "+name+"\n"
                                   for name,data in sorted(items.items())).encode()
    return archive(items)


def emit(kind,body):
    data=base64.b64encode(body).decode("ascii")
    print("R001 "+json.dumps(dict(case="file",name=kind,size=len(body),sha=hashlib.sha256(body).hexdigest())))
    for i in range(0,len(data),2400):
        print("AXFILE "+kind+" "+str(i)+" "+data[i:i+2400])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("target",type=Path)
    args=parser.parse_args()
    with args.target.open("xb") as handle:
        handle.write(bundle())
