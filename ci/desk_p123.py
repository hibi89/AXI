"""P123 pinned A to B. Exercise the same desk code that creates and restores the review copy.
Untrusted programs are never run. Execution of the exact fixture requires the prior Linux guard.
"""
from pathlib import Path
import sys,tempfile,os,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.desk_store import Workspace
from axi.desk_mission import ASK,METHOD
from axi.repair import PROJECTS
from axi.task import digest
from mission_runner import build,execute

def emit(key,**kw):
    print("R001 "+json.dumps(dict(case=key,os=sys.platform,**kw),sort_keys=True),flush=True)

def data(project,rows):
    if project=="A":
        return "input.csv",("vendor,receipt,cents\n"+"".join(f"{a},{b},{c}\n" for a,b,c in rows)).encode()
    return "imports/invoices.json",json.dumps([dict(shop=a,ref=b,minor=c) for a,b,c in rows]).encode()

def compare(lib,project,source,approved):
    docs=json.loads((ROOT/"docs"/"settlement_cases.v1.json").read_bytes())
    expected={x["id"]:list(x["expected"][key] for key in ("status","total_cents","count")) for x in docs["cases"]}
    actual=[]
    for label,before,after in [("base","D01","D01"),("cross","D02","D03"),("conflict","D04","D05"),
                               ("revision","D04","D06"),("same","D02","D08")]:
        rows=docs["inputs"][label]
        for index,items in enumerate((rows,rows[::-1],rows+[rows[0]])):
            dest,body=data(project,items)
            results=[]
            for stage,code in (("original",source),("revised",approved)):
                status,v=execute(lib,{PROJECTS[project][0]:code,dest:body},project,stage)
                assert status=="DONE"
                results.append(v)
            old=expected[before] if label!="same" else ["HOLD",None,None]
            assert results==[old,expected[after]],(project,label,index,results)
            actual.append([label,index,results])
    if project=="A":
        for stage,code in (("original",source),("revised",approved)):
            for bad in (b"vendor,receipt,cents\nx,A,abc\n",b"vendor,receipt\nx,A\n"):
                assert execute(lib,{"settle.py":code,"input.csv":bad},project,stage)==("DONE",["INVALID",None,None])
    dest,body=data(project,docs["inputs"]["cross"])
    assert execute(lib,{PROJECTS[project][0]:approved+b"\n",dest:body},project,"revised")==("REJECTED",None)
    emit("project_execution",project=project,rows=actual,sha=digest(actual),tests=len(actual)*2,
         corrupted_rejected=True,invalid=4 if project=="A" else 0)

def main():
    assert __debug__ and os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    with tempfile.TemporaryDirectory() as temp:
        home=Path(temp)
        lib=build(home) if sys.platform=="linux" else None
        if lib:
            flag,proof=execute(lib,{"readable":b"public"},op="probe")
            assert flag=="DONE" and proof["abi"]>=3
            emit("guard",proof=proof)
        db=Workspace(home/"workspace")
        n=None
        for project in ("A","B"):
            path,src,*_=PROJECTS[project]
            original=home/project/path
            original.parent.mkdir(parents=True)
            original.write_bytes(src.encode())
            req=ASK if project=="A" else "지난번처럼"
            j=db.enqueue("auto" if project=="A" else "repair",req,path=original,memory=n)
            r=db.run(j)
            assert r["status"]=="SOLVED" and r["rule"]==METHOD and r["reused"]==(project=="B"),r
            assert r["calls"]==0
            copy=db.apply(j)
            if lib:compare(lib,project,original.read_bytes(),copy.read_bytes())
            if project=="A":n=db.approve(j)
            db.close()
            db=Workspace(home/"workspace")
            assert db.recall(n)["rule"]==METHOD
            assert db.restore(j).read_bytes()==src.encode()==original.read_bytes()
            emit("project_copy",project=project,restored=True,original_unchanged=True,policy=digest(r["rule"]),
                 reused=r["reused"],execution="isolated" if lib else "NOT_RUN")
        for code in (src+"# warehouse\n",src.replace('"ref"','"receipt"')):
            k=db.enqueue("repair","지난번처럼",data=code,memory=n)
            assert db.run(k)["status"]=="HOLD"
        k=db.enqueue("repair","지난번처럼",data=src,memory=n)
        assert db.run(k)["status"]=="SOLVED"
        db.forget(n)
        try:db.apply(k)
        except ValueError:pass
        else:raise AssertionError("revoked experience applied")
        assert not db.path(db.get(k)).exists()
        emit("project_guards",scope_holds=2,revoked=True)
        db.close()
if __name__=="__main__":main()
