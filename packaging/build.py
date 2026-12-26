"""Build an offline Python 3.11 bundle from a fixed source checkout."""
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def archive(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return output.getvalue()


def read(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")


def build():
    sources = {"axi/" + f.name: read(f) for f in (ROOT / "src/axi").glob("*.py")}
    sources["__main__.py"] = b"from axi.__main__ import main\nraise SystemExit(main())\n"
    files = {"axi.pyz": archive(sources)}
    for name in ["operate.ps1", "OFFLINE.md", "AXI-Pocket.html", "portable.py", "verify-portable.ps1"]:
        files[name] = read(ROOT / "packaging" / name)
    for item in (ROOT / "fixtures").glob("*.json"):
        files["fixtures/" + item.name] = read(item)
    for name in ("requests.json", "oracle.json", "reference.json", "README.md"):
        folder = "benchmarks/backend40/"
        files[folder + name] = read(ROOT / folder / name)
    hashes = {path: hashlib.sha256(data).hexdigest() for path, data in files.items()}
    files["manifest.json"] = json.dumps(hashes, sort_keys=True, indent=2).encode()
    return archive(files)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    data = build()
    with path.open("xb") as out:
        out.write(data)
    print("AXI_BUNDLE", len(data), hashlib.sha256(data).hexdigest())
