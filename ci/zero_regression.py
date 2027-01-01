"""Pre-existing R027 case with no manually supplied recipe."""
import json,sys
from pathlib import Path
from time import perf_counter
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"src"),str(root/"ci")]
from axi.zero import answer,verify_answer
from speed_domains27 import TASKS
from axi.expression import Program

def solve():
    assert __debug__
    p=root/"reports/53130303002"/(sys.platform+".jsonl")
    records=[json.loads(line) for line in p.read_text(encoding="utf8").splitlines()]
    frozen=next(row for row in records if row["case"]=="choice" and row["name"]=="necklace")
    original=Program(frozen["routes"]["counter"])
    total=wrong=corrected=bad=held=0
    start=perf_counter()
    for a in range(51):
        for b in range(51):
            question=TASKS["necklace"][0].replace("red red",f"{a} red").replace("blue blue",f"{b} blue")
            proposal=original.run(dict(red=a,blue=b))
            result=answer(question,[proposal])
            truth=max(n for n in range(min(a,b)+1) if 3*n<=a+b)
            total+=1
            wrong+=int(proposal!=truth)
            if result["status"]=="HOLD":
                held+=1
                continue
            assert verify_answer(question,result)
            corrected+=int(result["audit"]["corrected"] and result["value"]==truth)
            bad+=int(result["value"]!=truth)
    print("R001 "+json.dumps(dict(case="regression",os=sys.platform,inputs=total,wrong=wrong,
          fixed=corrected,new_wrong=bad,hold=held,seconds=round(perf_counter()-start,4))))
    assert not held and not bad and wrong==corrected and corrected>0

if __name__=="__main__":
    solve()
