"""P01 limits and read-only behavior. Audit only within this short-lived test process."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import os
from axz_p64 import emit
from axz_p119 import denied,tree
from mission_scope import layout,snapshot
from mission_seed import seed,files


def run():
    active = False
    violations = []
    def audit(event,args):
        if not active:
            return
        if event in {"subprocess.Popen","os.system","os.remove","os.mkdir","os.rename","exec"} or event.startswith("socket."):
            violations.append(event)
        if event=="open" and (args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
            violations.append("write")
    sys.addaudithook(audit)
    for project in ("A","B"):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"합성"
            seed(root,project)
            original = root/"single.json"
            (root/".env").write_bytes(b"fake")
            (root/"__pycache__").mkdir()
            (root/"other.bin").write_bytes(b"\x00")
            placeholder = root/"never"
            placeholder.write_bytes(b"not used")
            os.link(placeholder,root/"link")
            before = tree(root)
            names = layout(project)
            active = True
            try:
                data = snapshot(root,project,names)
                partial = snapshot(root,project,[names[0]])
                for bad in ([],[".env"],["../a"],["link"],[names[0]]*2,[str(original)]):
                    denied(lambda:snapshot(root,project,bad))
            finally:
                active = False
            assert data["files"]==files(project)
            assert list(partial["files"])==[names[0]]
            assert data["excluded"]==["link","link","outside_allowlist","private_or_cache","private_or_cache"]
            assert tree(root)==before and not violations,violations
            def change(name):
                if name==sorted(names)[0]:
                    (root/name).write_bytes(b"edited")
            denied(lambda:snapshot(root,project,names,progress=change))
            assert (root/sorted(names)[0]).read_bytes()==b"edited"
            original.write_bytes(b"\0")
            denied(lambda:snapshot(root,project,["single.json"]))
            original.write_bytes(b"x"*8193)
            denied(lambda:snapshot(root,project,["single.json"]))
            for name in names:
                (root/name).write_bytes(b"x"*6200)
            denied(lambda:snapshot(root,project,names))
            for i in range(25):
                (root/str(i)).touch()
            denied(lambda:snapshot(root,project,[names[0]]))
            emit(method=project,tested=13,missed=0,selected=sorted(data["files"]),
                 excluded=data["excluded"],bytes=data["size"],hashes=data["hashes"],audit=violations)
