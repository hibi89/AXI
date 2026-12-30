"""Linux disposable-process controls. No generic subprocess fallback elsewhere."""
from tempfile import TemporaryDirectory
import sys
from axz_p64 import emit
from mission_runner import build,execute
from mission_seed import files


def run():
    if sys.platform!="linux":
        emit(method="isolation",tested=0,missed=0,status="NOT_RUN",reason="linux_only")
        return
    with TemporaryDirectory() as tmp:
        lib = build(tmp)
        values = {"readable":b"public"}
        status,proof = execute(lib,values,op="probe")
        assert status=="DONE" and proof["abi"]>=3 and proof["read"]=="public"
        emit(method="isolation",tested=6,missed=0,proof=proof,python=sys.version.split()[0])
        for op,state in (("timeout","TIMEOUT"),("cancel","CANCELLED"),("overflow","OVERFLOW"),("memory","MEMORY")):
            status,value = execute(lib,values,op=op,timeout=1)
            if op=="memory":
                assert status=="DONE" and value==state
            else:
                assert status==state and value is None,(status,value)
            assert execute(lib,values,op="probe")==("DONE",proof)
            emit(method=op,tested=2,missed=0,observed=state,clean_next=True)
        for p in ("A","B"):
            data = {k:v.encode() for k,v in files(p).items() if k not in ("policy.txt","single.json")}
            status,value = execute(lib,data,p)
            assert status=="DONE" and value==["OK",8,1]
            data[next(k for k in data if k.endswith(".py"))] += b"\n"
            assert execute(lib,data,p)==("REJECTED",None)
            emit(method=p,tested=2,missed=0,normal=value)
