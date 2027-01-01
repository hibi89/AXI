"""Author requests from briefs only, without access to any example questions, answers or software."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from zero_work_caller import Caller
from speed_r008 import runtime,emit
from axi.task import digest,canonical
import os


from briefs_r066 import BRIEFS


def write_request(brief,i):
    subject,fields,task=brief
    style=["부드러운 부탁","현장에서 하는 짧은 말","동료에게 보내는 메신저","구체적인 업무 지시"][i%4]
    return ("업무 메모를 보고 동료에게 할 한국어 질문을 작성해 주세요. "
            "모든 조건과 숫자 경계를 지키고 표의 열 이름과 분류 값은 그대로 사용하세요. "
            "상황 설명을 넣어도 됩니다. 지시를 추가하거나 직접 계산하지 마세요. "
            '자연스러운 문장 한두 개를 JSON {"text":"..."}로 반환합니다.\n'
            +"말투 "+style+"\n분야 "+subject+"\n열 이름 "+", ".join(fields)+"\n메모 "+task+" /no_think")


def generate(items,stem):
    records=[]
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for i,(name,q) in enumerate(items):
            model=Caller(1)
            answer=model.generate(write_request(q,i))
            text=answer.get("text","") if isinstance(answer,dict) else ""
            rec=dict(name=name,source=q,text=text if type(text) is str else "",call=model.calls[0])
            records.append(rec)
            emit("paraphrase",**rec)
    target=Path(os.environ["RUNNER_TEMP"])/(stem+".json")
    target.write_bytes(canonical(records).encode())
    emit("frozen",sha=digest(records),count=len(records),os=sys.platform)
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as out:
        out.write("fingerprint="+digest(records)+"\n")


if __name__=="__main__":
    assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    generate([(name,[subject,list(fields),job]) for name,subject,job,fields in BRIEFS],"axi-r066-prompts")
