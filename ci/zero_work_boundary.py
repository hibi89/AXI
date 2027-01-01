"""Generate overlooked time/selection restrictions and check both clients independently."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci"),str(ROOT/"tests")]
from test_zero_work_clarify import DATA
from zero_work_parity import compare,web_engine
from axi.zero_work import answer
from speed_r008 import emit

FLAGS=("주말","평일","최근","아침","저녁","지난해","내일","올해","외부","무료","이전","오전","최신","오후",
       "전용","국내","해외","지난달","수요일","오늘","연말","신청자만","그린만","수요일의","주중","퇴근 이후")
TITLES=("자료야.","자료입니다.","자료에서","메모에 따르면,","장부에서","대장이야.","명단입니다.","기록에서")
ASK=("전체 운임 합계를 알려줘.","모든 소요의 중앙값을 구해 주세요.","전체 건수를 확인해 주시겠어요?")
CLEAR=("업무 메모에 따르면,","정산 자료입니다.","대여 관리 장부에서","다음 기록에서","아래 자료를 보면,")


def generate():
    bad=[]
    for who in FLAGS+CLEAR:
        titles=TITLES if who in FLAGS else ("",)
        for title in titles:
            for question,value in zip(ASK,(850,30,3)):
                text=" ".join((who,title,question)).replace("  "," ")
                r=answer(text,DATA)
                expected=None if who in FLAGS else value
                if r.get("value")!=expected:
                    bad.append((text,r.get("value"),r.get("reason"),r.get("unresolved")))
                yield text,DATA,None
    emit("prose",unexpected=len(bad),examples=bad[:15],unique=sorted(set(x[0].split()[0] for x in bad)))
    if "--strict" in sys.argv:
        assert not bad


if __name__=="__main__":
    assert __debug__
    compare(generate(),web_engine())
