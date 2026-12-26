"""Prepare a private, relocatable AXI directory from a clean Windows CPython."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import stat
import sys
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path, directory=False):
    info = path.lstat()
    require(not getattr(info, "st_file_attributes", 0) & 1024 and
            (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode), "unexpected file type")


def files(root, *, ignore_workspace=False):
    pending = [root]
    while pending:
        parent = pending.pop()
        regular(parent, True)
        for path in parent.iterdir():
            if ignore_workspace and parent == root and path.name == '.axi':
                regular(path, True)
                continue
            if path.is_dir():
                regular(path, True)
                pending.append(path)
            else:
                regular(path)
                yield path


def runtime(base):
    regular(base, True)
    for name in ("python.exe", "python311.dll", "python3.dll", "vcruntime140.dll", "LICENSE.txt"):
        yield base/name
    if (base/"vcruntime140_1.dll").exists():
        yield base/"vcruntime140_1.dll"
    extensions = base/"DLLs"
    regular(extensions, True)
    for item in extensions.iterdir():
        if item.suffix.lower() == ".pyd" and item.stem in sys.stdlib_module_names:
            yield item
        elif item.name.lower() in {"sqlite3.dll","tcl86t.dll","tk86t.dll","libffi-8.dll",
                                   "libcrypto-3.dll","libssl-3.dll","libcrypto-3-x64.dll","libssl-3-x64.dll"}:
            yield item
    lib = base/"Lib"
    regular(lib, True)
    for item in lib.iterdir():
        if item.stem not in sys.stdlib_module_names or item.stem in ("ensurepip", "idlelib", "venv"):
            continue
        if item.suffix == ".py":
            yield item
        elif item.is_dir():
            for path in files(item):
                if path.suffix == ".py" and not {"__pycache__","test","tests"}.intersection(path.relative_to(item).parts):
                    yield path
    regular(base/"tcl", True)
    for name in ("tcl8.6","tk8.6","tcl8"):
        folder = base/"tcl"/name
        if name == "tcl8" and not folder.exists():
            continue
        for path in files(folder):
            if "demos" not in path.relative_to(folder).parts and path.suffix.lower() in (
                    ".tcl",".tm",".msg",".enc",".gif",".png",".xbm",".xpm",".txt",""):
                yield path


def launcher(command):
    lines = ["@echo off", "setlocal DisableDelayedExpansion", 'cd /d "%~dp0" || exit /b 2',
             'set "PATH=%SystemRoot%\\System32"', 'set "TCLLIBPATH="',
             'set "TCL_LIBRARY=%CD%\\runtime\\tcl\\tcl8.6"',
             'set "TK_LIBRARY=%CD%\\runtime\\tcl\\tk8.6"',
             'runtime\\python.exe -I -B -X utf8 app\\axi.pyz '+command,
             "exit /b %errorlevel%"]
    return ("\r\n".join(lines)+"\r\n").encode("ascii")


def verify(root, expected):
    regular(root, True)
    manifest = root/"inventory.json"
    regular(manifest)
    data = manifest.read_bytes()
    require(sha(data) == expected, "inventory changed")
    contents = json.loads(data)
    actual = {}
    for path in files(root, ignore_workspace=True):
        if path == manifest:
            continue
        actual[path.relative_to(root).as_posix()] = sha(path.read_bytes())
    require(actual == contents["files"], "file inventory mismatch")
    return dict(status="VERIFIED", inventory=expected, files=len(actual),
                bundle=contents["bundle"], python=contents["python"])


def private_bundle(archive, expected):
    """Use only a separately pinned AXI release, never files beside an unpacked program."""
    import re
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected), "provide ZIP SHA-256")
    regular(archive)
    with archive.open("rb") as stream:
        raw = stream.read(16*1024*1024+1)
    require(len(raw) <= 16*1024*1024 and sha(raw) == expected, "archive mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items = z.infolist()
        required = {"axi.pyz","AXI-Pocket.html","OFFLINE.md","operate.ps1","manifest.json",
                    "portable.py","verify-portable.ps1"}
        names = z.namelist()
        require(len(names) <= 512 and len({n.casefold() for n in names}) == len(names)
                and required <= set(names), "missing or repeated member")
        for item in items:
            name = item.filename
            require(item.compress_type == zipfile.ZIP_STORED and item.file_size == item.compress_size
                    and not item.flag_bits and item.file_size <= len(raw), "unsupported encoding")
            require(name in required or re.fullmatch(
                r"fixtures/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.json|benchmarks/backend40/(?:requests\.json|oracle\.json|reference\.json|README\.md)", name),
                "unknown member")
            require(not Path(name).is_reserved(), "reserved member")
        require(sum(x.file_size for x in items) <= len(raw), "size mismatch")
        manifest = json.loads(z.read("manifest.json"))
        require(type(manifest) is dict and set(manifest) == set(names)-{"manifest.json"},
                "manifest mismatch")
        for name, checksum in manifest.items():
            require(sha(z.read(name)) == checksum, "file mismatch")
        require(z.read("portable.py") == Path(__file__).read_bytes().replace(b"\r\n", b"\n"),
                "use the matching builder")
    return raw


def build(root, *, archive=None, expected=None):
    require(sys.platform == "win32" and sys.version_info[:2] == (3,11)
            and sys.flags.isolated and sys.prefix == sys.base_prefix, "use clean Windows CPython 3.11 -I")
    base = Path(sys.base_prefix).resolve()
    require(not root.resolve().is_relative_to(base), "choose a folder outside Python")
    if archive is not None:
        bundle = private_bundle(archive, expected)
    else:
        require(expected is None and not Path(__file__).with_name("manifest.json").exists()
                and not Path(__file__).with_name("axi.pyz").exists(), "provide the pinned ZIP")
        bundle = runpy.run_path(str(Path(__file__).with_name("build.py")))["build"]()
    root.mkdir(mode=0o700)
    index = {}
    def put(name, data):
        path = root/name
        require(path.resolve().is_relative_to(root.resolve()), "invalid destination")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
        index[name] = sha(data)
    for path in runtime(base):
        regular(path)
        put("runtime/"+path.relative_to(base).as_posix(),path.read_bytes())
    put("runtime/python311._pth",b"Lib\r\nDLLs\r\n.\r\n")
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        for name in archive.namelist():
            put("app/"+name,archive.read(name))
    for name,cmd in (("AXI.cmd","ui"),("Check.cmd","kit-check")):
        put(name,launcher(cmd))
    manifest = dict(python=sys.version.split()[0],bundle=sha(bundle),files=index)
    data = json.dumps(manifest,sort_keys=True,indent=1).encode()
    with (root/"inventory.json").open("xb") as out:
        out.write(data)
    return verify(root,sha(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--verify",metavar="INVENTORY_SHA256")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--sha256", metavar="ZIP_SHA256")
    args = parser.parse_args()
    try:
        if args.verify is not None:
            require(args.archive is None and args.sha256 is None, "verification only")
            result = verify(args.folder,args.verify)
        else:
            result = build(args.folder,archive=args.archive,expected=args.sha256)
    except (ValueError,OSError,KeyError,TypeError,RecursionError,RuntimeError,zipfile.BadZipFile) as exc:
        print(json.dumps(dict(status="HOLD",error=type(exc).__name__)))
        sys.exit(3)
    print(json.dumps(result))
