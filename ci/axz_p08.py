"""Fault injection inside disposable project A only. No external paths."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import project_a as project

EDIT = "manual revision\n"


def restore_copy(folder, dest, hook):
    journal = json.loads(project.read(folder/"journal.json"))
    if journal != dict(backup=project.BASE, consent=project.approval(folder)):
        raise ValueError("invalid journal")
    current = project.snapshot(folder)
    if any(current[k] not in (project.BASE[k], project.TARGET[k]) for k in current):
        return "HOLD"
    dest.mkdir()
    for k,v in journal["backup"].items():
        hook(k)
        project.put(dest/k,v)
    if project.snapshot(dest) != project.BASE:
        return "FAILED"
    if project.snapshot(folder) != current:
        return "HOLD"
    # A staged copy is not a completed in-place restoration.
    return "STAGED"


def trial(method, timing, name):
    with TemporaryDirectory() as tmp:
        folder,dest = Path(tmp)/"work",Path(tmp)/"restored"
        folder.mkdir()
        for k,v in project.BASE.items():
            project.put(folder/k,v)
        project.apply(folder,project.approval(folder))
        write = project.put
        if timing=="early":
            write(folder/name,EDIT)

        def inject(k):
            if timing=="during" and k==name:
                write(folder/name,EDIT)

        if method=="original":
            def replace(path,data):
                inject(path.name)
                write(path,data)
            with patch.object(project,"put",replace):
                try:
                    project.restore(folder)
                    status = "RESTORED"
                except ValueError as exc:
                    if str(exc)!="later edit":
                        raise
                    status = "HOLD"
        else:
            status = restore_copy(folder,dest,inject)
        data = project.snapshot(folder)
        lost = timing!="none" and data[name]!=EDIT
        if timing=="none":
            assert data == (project.BASE if method=="original" else project.TARGET)
            if method!="original":
                assert status=="STAGED" and project.snapshot(dest)==project.BASE
        if method!="original" and timing!="none":
            assert not lost and status=="HOLD"
        return dict(status=status,lost=lost)


def run():
    for method in ("original","copy"):
        rows = {t+"/"+n:trial(method,t,n) for t in ("early","during") for n in project.BASE}
        rows["control"] = trial(method,"none","policy.txt")
        print("LAB_RESULT "+json.dumps(dict(method=method,tested=len(rows),
             missed=sum(r["lost"] for r in rows.values()),cases=rows),sort_keys=True))
