"""Check the shipped desktop service against Qwen3 4B with no stub."""
import sys,os,json,time
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from speed_r008 import runtime,emit,SHA
from axi.desk_store import Workspace
from axi.desk_engine import LOCAL
from axi.task import digest

def test(root):
    base=Path(root)
    work=Workspace(base/"jobs")
    cases=[
        ("work","자료실 열쇠가 있으면 복사가 가능해. 복사가 가능해. 자료실 열쇠가 있어?",""),
        ("work","도구가 있고 재료가 있으면 수업을 한다. 수업을 하지 않는다. 재료가 있다. 도구가 있나요?",""),
        ("work","상태가 완료인 기록의 금액을 합산해 줘.","상태,금액\n완료,20\n대기,5"),
        ("draft","전시 안내를 두 문장으로 적어 줘.","전시장은 호수관입니다. 금요일 오전에 엽니다.")
    ]
    with runtime(base):
        for kind,q,data in cases:
            t=time.monotonic()
            i=work.enqueue(kind,q,data=data,model=LOCAL)
            r=work.run(i)
            status=r["status"]
            a=r.get("info",{}).get("audit",{})
            emit("desk_live",index=i,os=sys.platform,sha=SHA,calls=r.get("calls"),status=status,
                 model=r.get("info",{}).get("model"),answer=r.get("info",{}).get("value"),summary=r["summary"][:160],
                 decision=a.get("decision"),proposal=a.get("proposal"),witness=a.get("counterexample"),
                 ms=round(1000*(time.monotonic()-t),1))
            if i<=3:
                assert r.get("info",{}).get("model")=="received"
                assert r["calls"]==1 and status==("HOLD" if i==1 else "SOLVED")
            if i==2:assert r["info"]["value"]=="NO"
            if i==3:
                assert r["info"]["value"]==20
                n=work.approve(i)
            if i==4:
                assert status=="DRAFT"
                try:work.approve(i)
                except ValueError:pass
                else:raise AssertionError("draft approved")
    work.close()
    work=Workspace(base/"jobs")
    results=[]
    t=time.monotonic()
    for k in range(1,65):
        j=work.enqueue("work","지난번처럼",data=f"상태,금액\n대기,{k+9}\n완료,{k}\n완료,{k+10}",memory=n)
        out=work.run(j)
        assert out["reused"] and out["calls"]==0 and out["info"]["value"]==2*k+10 and out["info"]["selected"]==[2,3]
        results.append(out["info"]["value"])
    emit("desk_transfer",count=len(results),sha=digest(results),model_calls=0,ms=round(1000*(time.monotonic()-t),1))
    work.close()

if __name__=="__main__":
    assert __debug__ and os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    with TemporaryDirectory() as tmp:test(tmp)
