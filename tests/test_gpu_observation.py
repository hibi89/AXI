"""GPU observations use explicit opt-in and never merge independent devices."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT, unpack


DRIVER = r'''
import contextlib,io,json,os,sys,subprocess,time,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,sys.argv[1])
from axi import diagnostic
from axi.__main__ import main
assert str(diagnostic.__file__).startswith(sys.argv[1])
def doctor(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert main(["doctor",*args]) == 0
    result = json.loads(buf.getvalue())
    assert result["model"] == "NOT_RUN" and not Path(".axi").exists()
    return result

with patch.object(diagnostic,"_gpu_tool",side_effect=AssertionError("unexpected GPU lookup")):
    default = doctor()
    assert "gpu" not in default and default["resources"]["vram"]["status"] == "UNMEASURED"
actual = doctor("--gpu")["gpu"]
one = b"Example 4G, 555.21, 4096, 768, 3072\n"
two = one+b'"Example, second", 555.21, 8192, 0, 8192\n'
bad = [b"",b"bad",b"\xff",b"x, 123.4, 0, 0, 0",b"x, 123.4, -1, 0, 0",
       b"x, 123.4, 1024, 0, 1025",b"x, 123.4, 1024, 789, 300",b"x, 123.4, 1024 MiB, 0, 0",
       one+b"x, 123.4, 1024, -1, 0",one+b'"broken',one*65,b"x"*33000,
       b"\x00x, 123.4, 1024, 0, 0",b"x, N/A, 4096, 1024, 3072"]
with patch.object(diagnostic,"_gpu_tool",return_value=None):
    assert doctor("--gpu")["gpu"]["reason"] == "tool_missing"
with patch.object(diagnostic,"_gpu_tool",return_value=Path(sys.executable)), \
     patch.object(subprocess,"check_output") as query:
    query.return_value = one
    result = doctor("--gpu")
    first = result["resources"]["vram"]
    assert first == dict(status="MEASURED",total_bytes=4096<<20,available_bytes=3072<<20)
    assert query.call_args.args[0][0] == sys.executable
    assert "memory.free" in query.call_args.args[0][1]
    assert query.call_args.kwargs["cwd"] == Path(sys.executable).parent and query.call_args.kwargs["timeout"]==5
    assert diagnostic.gpu_snapshot() == [dict(name="Example 4G",driver="555.21",total_mib=4096,used_mib=768)]
    query.return_value = two
    many = doctor("--gpu")
    assert len(many["gpu"]["devices"]) == 2 and many["resources"]["vram"]["status"]=="UNMEASURED"
    for raw in bad:
        query.return_value = raw
        assert doctor("--gpu")["gpu"] == dict(status="UNMEASURED",devices=[],reason="invalid_output")
    for error,reason in [(PermissionError("private"),"query_failed"),
                         (subprocess.TimeoutExpired("private",5),"timeout"),
                         (subprocess.CalledProcessError(1,"private"),"query_failed")]:
        query.side_effect = error
        assert doctor("--gpu")["gpu"] == dict(status="UNMEASURED",devices=[],reason=reason)

desktop = sys.platform=="win32"
if desktop:
    from axi import ui
    window = ui.tk.Tk()
    errors = []
    window.report_callback_exception = lambda kind, exc, trace: errors.append(kind.__name__)
    single = result["gpu"]
    release = threading.Event()
    started = threading.Event()
    def wait_gpu():
        started.set()
        assert release.wait(5)
        return single
    def drain():
        until = time.monotonic()+6
        while desk.gpu_job is not None and time.monotonic()<until:
            window.update()
            time.sleep(.01)
        assert not errors and desk.gpu_job is None,errors
    with patch.object(diagnostic,"gpu_observation",side_effect=wait_gpu) as observe, \
         patch.object(ui.messagebox,"showinfo") as show:
        desk = ui.Desk(window)
        window.update()
        if sys.argv[2]=="current":
            assert desk.transfer_menu.entrycget(6,"label")=="AXNODE 승인 대조"
        assert not observe.called
        def request():
            desk.transfer_menu.invoke("GPU 메모리 점검")
        request()
        assert started.wait(2)
        request()
        flag = []
        window.after_idle(lambda:flag.append(1))
        window.update()
        assert flag and observe.call_count==1
        desk.buttons["새로고침"].invoke()
        release.set()
        drain()
        assert not show.called and "VRAM  미측정" in desk.resources.get()
        request()
        drain()
        assert "VRAM  3.00 / 4.00" in desk.resources.get()
        assert "3072 / 768 / 4096" in show.call_args.args[1]
        observe.side_effect = lambda:dict(status="UNMEASURED",devices=[],reason="timeout")
        request()
        drain()
        assert "VRAM  미측정" in desk.resources.get() and "시간 초과" in desk.status.get()
        observe.side_effect = lambda:many["gpu"]
        request()
        drain()
        assert "VRAM  미측정" in desk.resources.get() and "합산하지" in show.call_args.args[1]
        desk.worker.shutdown()
        window.destroy()
print(json.dumps(dict(host=actual,synthetic=first,invalid=len(bad),errors=3,devices=2,desktop=desktop)))
'''


def exercise(case,archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = unpack(case,root,*archive) if archive else ROOT/"src"
        proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),
                             "current" if not archive or archive[0]=="AXI-caa863f.zip" else "prior"],
                              cwd=root,capture_output=True,timeout=60)
        case.assertEqual(proc.returncode,0,proc.stderr[-850:])
        print("GPU_OBSERVATION",json.dumps(dict(archive=bool(archive),**json.loads(proc.stdout))),flush=True)


class GpuObservation(unittest.TestCase):
    def test_gpu_opt_in(self):
        exercise(self)

    def test_gpu_archive(self):
        exercise(self, ("AXI-34c727b.zip","8e9209ee9e06af9798a5a3a8642c2f8355d28ead07e43593729da1830798ab39"))
