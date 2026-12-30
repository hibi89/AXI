"""Audit CLI processing on synthetic records in a disposable working directory."""
from contextlib import redirect_stdout, chdir
from io import BytesIO, StringIO, TextIOWrapper
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import os
import sys
from unittest.mock import patch
from axz_p27 import cli
from axz_p15 import fixed


def samples():
    base = fixed()
    for k in base:
        for x in (None,False,[],{},0, -1, ""):
            yield k+"-"+type(x).__name__,dict(base,**{k:x}),"HOLD"
    for s in (" ","\t","\n","\x00","   \t ","\u200b","a"*8192):
        yield "project-label",dict(base,project=s),"HOLD"
    for key in ("receipt","vendor","cents"):
        for s in (" ","\t","\x00","",None, [],{}):
            yield "field-"+key,dict(base,fields=dict(base["fields"],**{key:s})),"HOLD"
    for s in (""," ", "\t","  \n","\n\n","# 설명\n"):
        yield "valid",dict(base,source=s+base["source"]),"HOLD" if s in (" ","\t") else "REVIEW"
    for s in ("거래처마다 전표 번호를 따로 세 줘","중복을 빼 줘","회사 전체에서 전표 번호만으로 중복을 빼 줘"):
        yield "known",dict(base,request=s),{"거":"REVIEW","중":"CHOOSE","회":"NO_CHANGE"}[s[0]]
    for i in range(1,40):
        yield "incomplete",dict(base,source=base["source"][:i]),"HOLD"


def exercise(fn):
    records = []
    for name,value,expected in samples():
        records.append((name,json.dumps(dict(spec=value)).encode(),expected))
    for raw in (b"{}",b"[]",b"null",b"{",b"\xff",b'{"spec":null,"spec":null}',b" "*65537):
        records.append(("malformed",raw,"HOLD"))
    effects = []
    active = False

    def guard(event,args):
        if not active:
            return
        if event=="open":
            if args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)==0:
                return
        elif not event.startswith(("socket.","subprocess.","os.exec","os.spawn")) and event not in (
                "os.system","os.mkdir","os.rmdir","os.rename","os.remove","os.link","os.symlink","os.chmod"):
            return
        effects.append(event)
        raise RuntimeError(event)

    sys.addaudithook(guard)
    mismatches = []
    with TemporaryDirectory() as tmp,chdir(tmp):
        for name,raw,expected in records:
            stream = StringIO()
            with patch.object(sys,"stdin",TextIOWrapper(BytesIO(raw))),redirect_stdout(stream):
                active = True
                try:
                    exitcode = fn()
                finally:
                    active = False
            result = json.loads(stream.getvalue())
            assert result["effects"]==[]
            assert exitcode==(0 if result["status"] in ("REVIEW","NO_CHANGE") else 3)
            if result["status"]!=expected:
                mismatches.append([name,expected,result["status"]])
        assert not effects and not list(Path(tmp).iterdir())
    return dict(tested=len(records),missed=len(mismatches),mismatches=mismatches,effects=effects)


def run():
    print("LAB_RESULT "+json.dumps(dict(method="cli_audit",**exercise(cli)),sort_keys=True))
