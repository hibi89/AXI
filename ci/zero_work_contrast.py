"""Question meaning exercise. Only development data are used here."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from axi.zero_work_model import resolve
from axi.zero_work_schema import normalize,Hold
from zero_work_probe import development
from zero_work_caller import Caller
from speed_r008 import runtime,emit


def tasks():
    for name,q,rows in development():
        if name in ("supply","course"):
            yield name,q,rows
    for i,(field,words,a,b) in enumerate([
        ("회신","답장을 보낸","응답","미응답"),
        ("향방","집으로 돌아온","귀가","체류"),
        ("좌석","남아 있는","공석","만석"),
        ("방문","한 번도 안 한","첫방문","재방문"),
        ("장치","고장 난","정상","불량"),
        ("결과","통과한","합격","탈락")]):
        yield "pilot"+str(i),field+"이 "+words+" 경우만 몇 건이야?",[{field:a},{field:b}]


if __name__=="__main__":
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name,q,data in tasks():
            schema,rows=normalize(data)
            model=Caller()
            try:
                rewritten,receipt=resolve(q,schema,rows,model)
                assert (rewritten,receipt)==resolve(q,schema,rows,receipt=receipt)
                info=receipt
            except Hold as error:
                info={"hold":str(error)}
            emit("reading",name=name,q=q,info=info,calls=model.calls)
    emit("complete",os=sys.platform)
