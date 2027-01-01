"""On the same inputs compare repeated verification from scratch to approved tree reuse."""
from pathlib import Path
import sys,os,tempfile,json,time,statistics
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.desk_engine import analyze
from axi.desk_store import Workspace
from axi.task import digest

Q="응답이 긴급이거나 지연이 15분을 넘는 건 몇 건일까? 단, 이미 종료된 건 제외해."
def make(n):
    src="응답,지연,상태\n"
    want=[]
    for index in range(1,31):
        alert=(n+index)%4==0
        minutes=(index*n+index)%41
        closed=(index+2*n)%7==0
        src+=("긴급" if alert else "보통")+","+str(minutes)+"분,"+("종료" if closed else "접수")+"\n"
        if (alert or minutes>15) and not closed:want.append(index)
    return src,want

def run():
    with tempfile.TemporaryDirectory() as tmp:
        s=Workspace(tmp)
        i=s.enqueue("auto",Q,data=make(0)[0])
        r=s.run(i)
        assert r["status"]=="SOLVED",r["summary"]
        n=s.approve(i)
        s.close()
        s=Workspace(tmp)
        costs=[[],[]]
        outputs=[]
        for k in range(1,101):
            data,want=make(k)
            for mode in (k%2,1-k%2):
                t=time.perf_counter_ns()
                # Include AXNODE read and hash verification, exclude DB job writes on both sides.
                z=analyze("work","지난번처럼" if mode else Q,data,memory=s.recall(n) if mode else None)
                costs[mode].append(round((time.perf_counter_ns()-t)/1000))
                assert z["calls"]==0 and z["status"]=="SOLVED"
                assert z["info"]["selected"]==want and z["info"]["value"]==len(want)
                outputs.append(want)
        for data in (make(0)[0].replace("분","원"),"응답,시간,상태\n긴급,15분,종료","응답,지연,상태\n긴급,?,접수"):
            j=s.enqueue("work","지난번처럼",data=data,memory=n)
            assert s.run(j)["status"]=="HOLD"
        print("R001 "+json.dumps(dict(case="desk_speed",os=sys.platform,n=100,sha=digest(outputs),rejected=3,
              median_us=list(map(statistics.median,costs)),total_us=list(map(sum,costs)),values=outputs[::40])))
        s.close()

if __name__=="__main__":run()
