"""Compare independently advanced offline workspaces. Only synthetic backups."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER, hashes


ROOT = Path(__file__).resolve().parents[1]


def exercise(case, archive=None, *, desktop=False):
    source = archive is None
    temp = tempfile.TemporaryDirectory()
    case.addCleanup(temp.cleanup)
    base = Path(temp.name)
    home, away, desk = (base/name for name in ("원본", "이동 사본", "대조"))
    driver = DRIVER
    if archive is None:
        driver = DRIVER.replace('runpy.run_path("axi.pyz", run_name="__main__")',
                                'sys.path.insert(0, '+repr(str(ROOT/"src"))+')\n'
                                'runpy.run_module("axi", run_name="__main__")')
        archive = ROOT/"packaging"/"AXI-2bec5e5.zip"
        case.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         "b4c2d52327e6be8254c1c80ab28985e7295ef8938d1f63a972cd413d9cbc05f4")
    with zipfile.ZipFile(archive) as z:
        for name, digest in json.loads(z.read("manifest.json")).items():
            case.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
        for folder in (home, away, desk):
            z.extractall(folder)
    calls = []

    def cli(where, *args, code=0):
        calls.append(args[0])
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", driver, *args],
                              cwd=where, timeout=60, capture_output=True)
        case.assertEqual(proc.returncode, code, (args[:2], proc.stdout[-380:], proc.stderr[-380:]))
        return json.loads(proc.stdout)

    def backup(where):
        data = cli(where, "snapshot", "create")
        path = where/data["folder"]
        return (str(path), data["evidence"], data["authority"])

    def compare(a, b, code=3):
        result = cli(desk, "snapshot", "compare", "--left", *a, "--right", *b, code=code)
        case.assertFalse((desk/".axi").exists())
        case.assertEqual(result["status"], "HOLD" if code else "IDENTICAL")
        for value in (seed, pending, "private-reason", "store.sqlite", str(base), key):
            case.assertNotIn(value, json.dumps(result, ensure_ascii=False))
        return result

    task = ("task", "submit", "--spec", "fixtures/settlement.json")
    seed = cli(home, *task)["run_id"]
    cli(home, "run", seed, "--auto")
    key = cli(home, "experience", "extract", seed)["node"]
    cli(home, "experience", "verify", key, "1")
    cli(home, "experience", "promote", key, "1", "--reason", "private-reason")
    pending = cli(home, *task)["run_id"]
    initial = backup(home)
    shutil.copytree(initial[0], away/"backup")
    copy = (str(away/"backup"), *initial[1:])
    same = compare(initial, copy, 0)
    case.assertEqual(sum(same["tasks"].values()), 0)
    cli(away, "snapshot", "restore", "backup", "--evidence", initial[1],
        "--authority", initial[2], "--approve")
    rebound_ref = backup(away)
    rebound = compare(initial, rebound_ref)
    case.assertEqual(sum(rebound["tasks"].values()), 0)
    case.assertEqual(sum(rebound["active_but_revoked_elsewhere"].values()), 0)
    for folder, marker in ((home, "home"), (away, "away")):
        (folder/".axi"/"shared.txt").write_text(marker, encoding="utf8")
        (folder/".axi"/(marker+".txt")).write_text("unique", encoding="utf8")
    files_only = compare(backup(home), backup(away))
    case.assertEqual(files_only["files"], dict(left_only=1, right_only=1, changed=1))
    case.assertEqual(sum(files_only["tasks"].values()), 0)
    case.assertEqual(sum(files_only["active_only"].values()), 0)
    cli(home, *task)
    cli(away, *task)
    events = cli(home, "run", pending)["events"]
    case.assertEqual(events[-1]["state"], "COMPLETED")
    cli(away, "experience", "revoke", key, "1", "--reason", "private-reason")
    left, right = backup(home), backup(away)
    before = hashes(home), hashes(away)
    forward, reverse = compare(left, right), compare(right, left)
    for data, side in ((forward, "left"), (reverse, "right")):
        case.assertEqual(data["reason"], "different_snapshots")
        case.assertEqual(data["tasks"], dict(left_only=1, right_only=1, changed=1))
        counts = dict(left=0, right=0)
        counts[side] = 1
        case.assertEqual(data["active_only"], counts)
        case.assertEqual(data["active_but_revoked_elsewhere"], counts)
    case.assertEqual(compare(left, (right[0], right[1], left[2])),
                     dict(status="HOLD", reason="authority_mismatch"))
    case.assertEqual(compare((left[0], right[1], left[2]), right),
                     dict(status="HOLD", reason="snapshot_inventory_changed"))
    broken = base/"broken"
    shutil.copytree(right[0], broken)
    (broken/"data"/"store.sqlite").write_bytes(b"broken")
    case.assertEqual(compare(left, (str(broken), *right[1:])),
                     dict(status="HOLD", reason="snapshot_contents_changed"))
    other = base/"separate"
    with zipfile.ZipFile(archive) as z:
        z.extractall(other)
    cli(other, *task)
    case.assertEqual(compare(left, backup(other)), dict(status="HOLD", reason="unrelated_workspaces"))
    if (source or desktop) and sys.platform == "win32":
        workspace = base/"별도 화면"
        workspace.mkdir()
        target = ROOT/"src" if source else desk/"axi.pyz"
        probe = ROOT/"tests"/"backup_ui_probe.py"
        payload = dict(refs=[initial, copy, rebound_ref, left, right, (str(broken), *right[1:])],
                       private=[seed, pending, key, "private-reason", str(base)], expected=forward)
        result = subprocess.run([sys.executable, "-I", "-X", "utf8", str(probe), str(target)],
                                cwd=workspace, input=json.dumps(payload).encode(),
                                timeout=90, capture_output=True)
        case.assertEqual(result.returncode, 0, result.stderr[-750:])
        record = json.loads(result.stdout)
        case.assertEqual(record["cases"], 9)
        print("PAIR_DESK", json.dumps(dict(source=source, **record), ensure_ascii=True), flush=True)
    case.assertEqual(before, (hashes(home), hashes(away)))
    print("PAIR_CHECK", json.dumps(dict(processes=len(calls), same=same["status"], file_delta=files_only["files"],
          forward=forward, reverse=reverse["active_but_revoked_elsewhere"])), flush=True)


class CompareSource(unittest.TestCase):
    def test_pair_source(self):
        exercise(self)
