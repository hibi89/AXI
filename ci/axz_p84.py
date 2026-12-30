"""Linux child-only seccomp socket-denial experiment for stock Python. No host changes."""
import ctypes as c
import errno
import hashlib
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory


def block():
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p,c.c_uint32,c.c_int,c.c_uint]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_release.argtypes = [c.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)
    assert ctx
    try:
        for name in (b"socket",b"socketpair",b"connect",b"sendto",b"sendmsg",b"io_uring_setup"):
            number = lib.seccomp_syscall_resolve_name(name)
            assert number>=0
            assert lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,number,0)==0
        assert lib.seccomp_load(ctx)==0
    finally:
        lib.seccomp_release(ctx)
    for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
        try:
            socket.socket(family,socket.SOCK_STREAM).close()
        except PermissionError as e:
            assert e.errno==errno.EPERM
        else:
            raise AssertionError("socket allowed")


def child():
    block()
    runs = []
    for name,payload in (("review","axi_review_data.json"),("window","axi_window_example.json")):
        raw = Path(payload).read_bytes()
        for i in range(2):
            p = subprocess.run([sys.executable,"-I","-B","axi_"+name+".py"],
                               input=raw,capture_output=True,timeout=15)
            assert p.returncode==0 and not p.stderr
            output = json.loads(p.stdout)
            assert output["status"]=="REVIEW" and not output["effects"]
            if name=="window":
                assert output["value"]==3
            else:
                assert output["sample"]["after"]["total_cents"]==200
            runs.append(hashlib.sha256(p.stdout).hexdigest())
        assert runs[-1]==runs[-2]
    print(json.dumps(runs))


def run():
    if sys.platform!="linux":
        print('LAB_RESULT {"method":"windows_filter_not_run","tested":0,"missed":0}')
        return
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        for item in ("axi_review.py","axi_window.py","axi_review_data.json","axi_window_example.json"):
            shutil.copyfile(Path(__file__).with_name(item),home/item)
        def manifest():
            return {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in home.iterdir()}
        old = manifest()
        p = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"child"],
                           cwd=home,capture_output=True,env={"LANG":"C.UTF-8"},timeout=80)
        assert not p.returncode,p.stderr[-600:]
        assert manifest()==old
        print("LAB_RESULT "+json.dumps(dict(method="linux_deny_sockets",tested=7,missed=0,
              assets=old,outputs=json.loads(p.stdout))))


if __name__=="__main__" and sys.argv[1:]==["child"]:
    child()
