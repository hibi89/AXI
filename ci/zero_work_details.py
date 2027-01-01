"""Extra development diagnostics with variable thresholds and narrative records."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json
from axi.zero_work import answer
QUESTION="재고가 기준보다 적은 곳의 비용을 합산해 줘."
EXAMPLES=[
    QUESTION+"\n재고,기준,비용\n7,8,10\n9,9,8\n8,7,11",
    "오전은 빼고 남은 건의 합계를 구해줘.\n구분,비용\n오전,14\n오후,3",
    "방문이 3회 이상인 사람은 누구야? 소라는 방문 2회, 분류 일반. 아라는 방문 4회, 분류 특별.",
    "보라는 시간 3분, 유형 정시. 가온은 시간 7분, 유형 지연. 시간이 5분을 넘는 사람은 몇 명이야?",
    "비용이 예산을 초과한 행의 이름 목록을 보여 줘.\n이름,비용,예산\n노랑,10,11\n연두,9,8",
    "무게가 한도 이하인 경우의 이름을 나열해줘.\n한도(kg),이름,무게(kg)\n3,하늘,3\n22,구름,23",
    "점수가 기준보다 높으면 몇 명?\n점수,기준\n11,5\n10,10",
    "등급이 우수이고 수량이 목표보다 많은 기록의 금액을 합쳐줘.\n등급,수량,목표,금액\n우수,12,10,3\n보통,15,13,6",
    "Count entries with more than 3 retries unless the state is closed.\nstate,retries\nopen,4\nclosed,4\nopen,3",
    "Sum the cost for orders where status is paid and units >= 3.\nunits,status,cost\n3,paid,5\n4,open,7\n2,paid,9",
    "물량이 한도 미만이고 물량이 2개 이상인 건수\n물량(개),한도(개)\n5,6\n2,2\n1,6",
]


if __name__=="__main__":
    for i,q in enumerate(EXAMPLES):
        v=answer(q)
        print("R001 "+json.dumps(dict(case="note",i=i,value=v.get("value"),why=v.get("reason"),selected=v.get("selected"))))
