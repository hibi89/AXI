"""Rebuild the candidate byte-for-byte, then run the extracted copy offline."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"packaging"))
import build


def check():
    if not __debug__:
        raise RuntimeError("assertions required")
    paths = ["mvp.py", "AXI-MVP.cmd", "MVP.md", "ci/demo_a.py", "ci/project_a.py",
             "ci/public_mission.py", "docs/settlement_cases.v1.json", "packaging/build.py"]
    paths.extend("packaging/"+name for name in
                 ["operate.ps1", "OFFLINE.md", "AXI-Pocket.html", "portable.py", "verify-portable.ps1"])
    paths.extend("benchmarks/backend40/"+name for name in
                 ["README.md", "oracle.json", "reference.json", "requests.json"])
    for pattern in ("fixtures/*.json", "src/axi/*.py"):
        paths.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern))
    files = {name:build.read(ROOT/name) for name in paths}
    files["AXI-MVP.cmd"] = files["AXI-MVP.cmd"].replace(b"\n", b"\r\n")
    bundle = ROOT/"mvp-dist/AXI-MVP.zip"
    data = bundle.read_bytes()
    expected = build.archive(files)
    if data != expected:
        with zipfile.ZipFile(bundle) as z:
            changed = [name for name in paths if name not in z.namelist() or z.read(name) != files[name]]
        raise ValueError((changed, len(data), len(expected)))
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/"AXI 작업 사본"
        with zipfile.ZipFile(bundle) as z:
            assert z.testzip() is None
            z.extractall(dest)
        exe = [sys.executable, "-I", "-B", "-X", "utf8", str(dest/"mvp.py")]
        for request, decision, status in [("중복을 빼 줘", "CHOOSE", 3),
                                          ("거래처마다 전표 번호를 따로 세 줘", "DRAFT", 0),
                                          ("회사 전체에서 전표 번호만으로 중복을 빼 줘", "NO_CHANGE", 0),
                                          ("원본을 덮어써 줘", "HOLD", 3)]:
            proc = subprocess.run(exe+["--preview", "B", request], cwd=tmp,
                                  capture_output=True, timeout=12)
            assert proc.returncode == status, proc.stderr
            assert json.loads(proc.stdout)["decision"] == decision
        assert not list(dest.glob("AXI-*/report.html"))
        subprocess.run(exe, check=True, cwd=tmp, timeout=175)
        report, = dest.glob("AXI-*/report.html")
        html = report.read_text(encoding="utf8")
        result = json.loads(report.with_name("evidence.json").read_bytes())
        assert all(term in html for term in ("150센트", "250센트", "두 파일 복구", "evidence.json"))
        assert "https://" not in html and "http://" not in html and "<script" not in html
        assert len(result["B"]) == 24 and not (dest/".axi").exists()
        assert all((dest/name).read_bytes() == value for name, value in files.items())
        print("MVP_ZIP", hashlib.sha256(data).hexdigest(), len(data), len(files), flush=True)
        print("DEMO_A", json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    check()
