"""Rewrite descriptions without examples or solutions."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from zero_work_caller import Caller
from speed_r008 import runtime,emit
from axi.task import digest,canonical
import os


from order_questions_r070 import FRAGMENTS


def write_request(brief,i):
    kind,q=brief
    style=["짧은 구어체","자연스러운 동료 사이의 부탁","정중한 업무 요청","메신저"][i%4]
    return ("아래 한국어 질문의 문체나 표현을 바꿔 주세요. 명단, 이름과 모든 조건은 그대로 살리세요. "
            "조건을 추가하거나 직접 풀지 마세요. "
            '질문 전체를 JSON {"text":"..."}에 담으세요.\n'
            +"말투 "+style+"\n질문 "+q+" /no_think")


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
    generate([(name,[kind,q]) for name,kind,q in FRAGMENTS],"axi-r070-rewrites")
