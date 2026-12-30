"""Bounded synthetic project snapshots. Operate only inside a trusted disposable parent."""
import hashlib
import os
from pathlib import Path
import stat
from axi.task import require,relative,digest
from axi.repair import PROJECTS

LIMIT = 8192
TOTAL = 16384
ENTRIES = 24


def layout(project):
    require(project in PROJECTS,"project")
    code = PROJECTS[project][0]
    return (code,"policy.txt","single.json","input.csv") if project=="A" else (
        code,"single.json","imports/invoices.json")


def safe(info):
    return not stat.S_ISLNK(info.st_mode) and not getattr(info,"st_file_attributes",0)&1024


def directory(path):
    info = path.lstat()
    require(safe(info) and stat.S_ISDIR(info.st_mode),"unsafe folder")
    return info.st_dev,info.st_ino


def fingerprint(info):
    require(safe(info) and stat.S_ISREG(info.st_mode) and info.st_nlink==1,"unsafe leaf")
    require(0<=info.st_size<=LIMIT,"file limit")
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def read(root,name):
    parts = relative(name).parts
    current = root
    folders = [(root,directory(root))]
    for part in parts[:-1]:
        current = current/part
        folders.append((current,directory(current)))
    path = current/parts[-1]
    pin = fingerprint(path.lstat())
    flags = os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)
    with os.fdopen(os.open(path,flags),"rb") as handle:
        require(fingerprint(os.fstat(handle.fileno()))==pin,"opened different file")
        data = handle.read(LIMIT+1)
        require(len(data)==pin[2] and fingerprint(os.fstat(handle.fileno()))==pin,"read changed")
    require(fingerprint(path.lstat())==pin and all(directory(p)==v for p,v in folders),"changed path")
    require(b"\0" not in data,"binary")
    return data.decode("utf-8"),pin


def inventory(root,project):
    names = layout(project)
    allowed = {str(Path(n).parent) for n in names if "/" in n}
    skip = []
    count = 0
    selected = []
    def scan(base):
        nonlocal count
        directory(base)
        with os.scandir(base) as files:
            for entry in files:
                count += 1
                require(count<=ENTRIES,"entry limit")
                path = Path(entry.path)
                name = path.relative_to(root).as_posix()
                st = path.lstat()
                if not safe(st) or (stat.S_ISREG(st.st_mode) and st.st_nlink!=1):
                    skip.append("link")
                elif name in allowed and stat.S_ISDIR(st.st_mode):
                    scan(path)
                elif name in names and stat.S_ISREG(st.st_mode):
                    selected.append(name)
                elif path.name.startswith(".") or path.name=="__pycache__":
                    skip.append("private_or_cache")
                else:
                    skip.append("outside_allowlist")
    scan(root)
    return sorted(selected),sorted(skip)


def snapshot(root,project,selection,*,progress=None):
    require(type(selection) in (list,tuple) and 0<len(selection)<=len(layout(project)) and
            all(type(k) is str and k in layout(project) for k in selection)
            and len(set(selection))==len(selection),"selection")
    origin = directory(root)
    names,excluded = inventory(root,project)
    require(set(selection)<=set(names),"missing")
    copies,stamps = {},{}
    size = 0
    for name in sorted(selection):
        copies[name],stamps[name] = read(root,name)
        size += stamps[name][2]
        require(size<=TOTAL,"size limit")
        if progress:
            progress(name)
    for name in copies:
        require(read(root,name)==(copies[name],stamps[name]),"source changed")
    require(directory(root)==origin,"replaced root")
    return dict(project=project,origin=origin,excluded=excluded,files=copies,
                hashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in copies.items()},
                stamps=stamps,size=size)
