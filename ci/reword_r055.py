"""Generate free Korean prose without access to any matching expressions or reference rows."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from zero_work_caller import Caller
from speed_r008 import runtime,emit
from axi.task import digest,canonical
import os


def write_request(q,style):
    return ("다음 요청을 동료에게 말하듯 자연스러운 한국어로 완전히 바꿔 쓰세요. "
        "숫자와 단위, 열 이름과 분류 값, 초과·이상 등 경계의 포함 여부, 그리고·또는·제외의 의미를 그대로 보존하세요. "
        "새 조건, 설명, 답, 꾸밈기호는 추가하지 마세요. "
        +["순서를 바꿔도 됩니다.","짧게 부탁해 보세요.","뜻이 통하도록 문장을 나눠도 됩니다."][style%3]+
        ' 새 요청만 {"text":"..."} 형식으로 출력합니다.\n\n'+q+" /no_think")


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
    from cases_r055 import PROBLEMS
    assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    generate([(name,q) for name,q,fields in PROBLEMS if not q[0].isascii()],"axi-r055-words")
