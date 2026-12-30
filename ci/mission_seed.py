"""Create two public test directories from source constants. No file import."""
import json
from axi.repair import PROJECTS
from axi.task import canonical


def files(project):
    path,source,*_ = PROJECTS[project]
    data = {path:source,"single.json":canonical(dict(rows=[["x","1",8],["x","1",8]],expected=["OK",8,1]))}
    if project=="A":
        data.update({"policy.txt":"receipt\n",
                     "input.csv":"vendor,receipt,cents\nx,1,8\nx,1,8\ny,1,8\n"})
    else:
        data["imports/invoices.json"] = canonical([dict(shop=s,ref="1",minor=8) for s in ("x","x","y")])
    return data


def seed(root,project):
    root.mkdir()
    for name,text in files(project).items():
        p = root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as handle:
            handle.write(text.encode("utf-8"))
