"""Development-only view of machine paraphrases. No change to original labels."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import os
from axi.task import digest,parse
from axi.zero_work import answer,verify
from zero_work_cases import ROWS,VALID
from speed_r008 import emit


if __name__=="__main__":
    records=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r053.json").read_bytes())
    assert digest(records)==sys.argv[1]
    for item in records:
        q=item["text"]
        ref,selected=VALID[int(item["name"])][1:]
        result=answer(q,ROWS)
        if result["status"]=="SOLVED":
            assert verify(q,ROWS,result)
        emit("paraphrase_test",name=item["name"],status=result["status"],value=result.get("value"),
             selected=result.get("selected"),reason=result.get("reason"),
             same_answer=result.get("value")==ref and result.get("selected")==selected)
    emit("complete",os=sys.platform,sha=digest(records),count=len(records))
