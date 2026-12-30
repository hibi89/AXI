"""Restart from an isolated, immutable recovery generation after process death."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import json
import os
import subprocess

sys.path.insert(0,str(Path(__file__).resolve().parent))
import project_a as project


def stage(root,cut):
    source = root/"source"
    journal = json.loads(project.read(source/"journal.json"))
    if journal != dict(backup=project.BASE,consent=project.approval(source)):
        return "INVALID"
    before = project.snapshot(source)
    if any(before[k] not in (project.BASE[k],project.TARGET[k]) for k in before):
        return "HOLD"
    for index in range(32):
        dest = root/("generation-%02d"%index)
        try:
            dest.mkdir()
            break
        except FileExistsError:
            continue
    else:
        return "FULL"
    if cut==0:
        os._exit(83)
    for i,(name,value) in enumerate(journal["backup"].items(),1):
        project.put(dest/name,value)
        if cut==i:
            os._exit(83)
    if project.snapshot(dest)!=project.BASE or project.snapshot(source)!=before:
        return "HOLD"
    project.put(dest/"ready.json",json.dumps(dict(source=project.hashes(before),
                output=project.hashes(project.BASE)),sort_keys=True))
    if cut==3:
        os._exit(83)
    return "STAGED"


def find(root):
    source = project.snapshot(root/"source")
    if any(source[k] not in (project.BASE[k],project.TARGET[k]) for k in source):
        return []
    result = []
    for dest in sorted(root.glob("generation-*")):
        if dest.is_symlink() or not dest.is_dir():
            continue
        try:
            meta = json.loads(project.read(dest/"ready.json"))
            if meta == dict(source=project.hashes(source),output=project.hashes(project.BASE)) and project.snapshot(dest)==project.BASE:
                result.append(dest)
        except (ValueError,OSError):
            continue
    return result


def resume(root):
    if find(root):
        return "EXISTING"
    return stage(root,None)


def trial(cut):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root/"source"
        source.mkdir()
        for k,v in project.BASE.items():
            project.put(source/k,v)
        project.apply(source,project.approval(source))
        proc = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(cut)],
                              cwd=root,timeout=15)
        assert proc.returncode==83
        assert len(find(root))==int(cut==3)
        status = resume(root)
        assert status==("EXISTING" if cut==3 else "STAGED")
        assert resume(root)=="EXISTING" and len(find(root))==1
        assert project.snapshot(source)==project.TARGET
        ready = find(root)[0]
        project.put(ready/"policy.txt","later manual edit")
        assert not find(root)
        assert resume(root)=="STAGED"
        assert project.read(ready/"policy.txt")=="later manual edit"
        assert len(find(root))==1
        project.put(source/"policy.txt","source edit")
        assert not find(root) and resume(root)=="HOLD"
        assert project.read(source/"policy.txt")=="source edit"
        return dict(cut=cut,status=status)


def run():
    result = [trial(i) for i in range(4)]
    print("LAB_RESULT "+json.dumps(dict(method="restart",tested=len(result),missed=0,
          cuts=result),sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in ("0","1","2","3"):
        raise SystemExit("fixture child only")
    stage(Path.cwd(),int(sys.argv[1]))
