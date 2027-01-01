"""Unscored real draft collection for the policy demonstration. No answer keys."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from speed_r008 import runtime,emit,SHA
from zero_work_caller import Caller
from speed_r055 import Replay
from axi.zero_work import answer,verify
from axi.zero_policy import prompt
from axi.task import digest
import os

SAMPLES=[
 ("poster","전시가 취소되면 입장료가 환불된다. 입장료가 환불되면 확인서가 필요하다. 확인서가 필요하지 않다. 전시가 취소되나요?"),
 ("access","자료실 열쇠가 있으면 복사가 가능해. 복사가 가능해. 자료실 열쇠가 있어?"),
 ("studio","등록이 완료되고 사진이 있으면 명찰이 발급된다. 등록이 완료된다. 명찰이 발급되나요?"),
 ("night","야간반이면 연습실 예약이 가능하다. 초급반이면 야간반이다. 초급반이다. 연습실 예약이 가능한가요?"),
 ("candle","심지가 있거나 전원이 있으면 점등이 가능하다. 점등이 불가능하다. 심지가 있나요?"),
 ("manual","바람이 없으면 행사가 연기된다. 행사가 연기되면 방송이 필요하다. 방송이 필요하지 않다. 바람이 있나요?"),
 ("pair","기록이 있으면 조회가 가능하다. 기록이 없다. 조회가 가능한가?"),
 ("print","라벨이 있으면 선적이 가능하다. 선적이 불가능하다. 라벨이 있다. 선적이 가능한가?"),
 ("mirror","특별전이면 해설이 있다. 특별전이 아니면 해설이 있다. 해설이 있나요?"),
 ("flower","도구가 있고 재료가 있으면 수업을 한다. 수업을 하지 않는다. 재료가 있다. 도구가 있나요?"),
 ("ticket","입장권이 있으면 음료가 있다. 음료가 없으면 교환권이 있다. 음료가 없다. 입장권이 있나요?"),
 ("views","회원이면 차를 받는다. 차를 받으면 영수증이 있다. 영수증이 없다. 회원인가요?"),
]

if __name__=="__main__":
    assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    saved=[]
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name,q in SAMPLES:
            model=Caller(1)
            raw=model.generate(prompt(q))
            r=answer(q,draft=raw)
            if r.get("audit"):
                assert verify(q,None,r,draft=raw)
                live=answer(q,model=Replay(model.calls))
                assert live["model"]=="received" and dict(live,model="off")==r
            item=dict(name=name,q=q,call=model.calls[0],result=r)
            saved.append(item)
            emit("policy_demo",**item)
    emit("frozen",count=len(saved),os=sys.platform,sha=digest(saved),model=SHA)
