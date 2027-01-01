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

FILES=("zero_work","zero_work_model","zero_work_schema","zero_work_read","zero_work_learn")
WEB=Path(__file__).parent/"zero_work"
VERSION_NAME="1.3"


def web_engine():
    raw=json.dumps(dict(version=VERSION,language=language(),titles=TITLES,links=LINKS,ops=OPS,reasons=REASONS),
                   ensure_ascii=False,sort_keys=True,separators=(",",":"))
    body="const AX_WORK="+raw+";\n"+old.text(WEB/"work.js")+"\n"
    assert "</script" not in body.lower()
    return body
