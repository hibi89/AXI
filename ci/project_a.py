"""Closed synthetic project A only. No user paths, arbitrary patches or model output."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PROGRAM = '''import csv, json
from pathlib import Path

def settle(path):
    amounts = {}
    with path.open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["receipt"]
            amount = int(row["cents"])
            if amounts.setdefault(key, amount) != amount:
                return ["HOLD", None, None]
    return ["OK", sum(amounts.values()), len(amounts)]

if __name__ == "__main__":
    try:
        print(json.dumps(settle(Path("input.csv"))))
    except (ValueError, KeyError):
        print(json.dumps(["INVALID", None, None]))
'''
BASE = {"settle.py": PROGRAM, "policy.txt": "receipt\n"}
EDITS = {"settle.py": ('key = row["receipt"]', 'key = (row["vendor"], row["receipt"])'),
         "policy.txt": ("receipt\n", "vendor_receipt\n")}
TARGET = {k: v.replace(*EDITS[k]) for k, v in BASE.items()}
ROOT = Path(__file__).resolve().parents[1]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def put(path, text):
    tmp = path.with_name(path.name + ".pending")
    with tmp.open("x", encoding="utf8", newline="") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8192:
        raise ValueError("not fixture")
    return path.read_bytes().decode()


def snapshot(folder):
    return {k: read(folder/k) for k in BASE}


def hashes(data):
    return {k: sha(v) for k, v in data.items()}


def propose(data):
    if data != BASE:
        raise ValueError("source changed")
    proposal = []
    for k, (old, new) in EDITS.items():
        if data[k].count(old) != 1:
            raise ValueError("ambiguous edit")
        start = data[k].index(old)
        proposal.append(dict(file=k, requirement="P04", before=sha(data[k]),
                             span=[start, start+len(old)], old=old, new=new))
    return proposal


def preview(data, edits):
    # Allow only the reviewed two edits, once each, for this exact fixture.
    if edits != propose(data):
        raise ValueError("unexpected edits")
    out = data.copy()
    for edit in edits:
        start, end = edit["span"]
        k = edit["file"]
        out[k] = data[k][:start] + edit["new"] + data[k][end:]
    if out != TARGET:
        raise ValueError("unexpected target")
    return out


def trial(folder, rows):
    if snapshot(folder) not in (BASE, TARGET):
        raise ValueError("not a fixed program")
    with TemporaryDirectory() as workspace:
        return run_csv(folder, rows, Path(workspace))


def run_csv(folder, rows, workspace):
    with (workspace/"input.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["vendor", "receipt", "cents"])
        writer.writerows(rows)
    result = subprocess.run([sys.executable, "-I", "-B", str(folder/"settle.py")], cwd=workspace,
                            capture_output=True, timeout=8, check=True)
    return json.loads(result.stdout)


def approval(folder):
    return sha(json.dumps([str(folder.resolve()), hashes(BASE), hashes(TARGET)], sort_keys=True))


def apply(folder, consent, interrupt=False):
    record = folder/"journal.json"
    if consent != approval(folder) or snapshot(folder) != BASE or record.exists():
        raise ValueError("stale approval")
    put(record, json.dumps({"backup": BASE, "consent": consent}))
    for k in BASE:
        if read(folder/k) != BASE[k]:
            raise ValueError("conflict")
        put(folder/k, TARGET[k])
        if interrupt:
            os._exit(83)


def restore(folder):
    record = json.loads(read(folder/"journal.json"))
    if record != {"backup": BASE, "consent": approval(folder)}:
        raise ValueError("invalid journal")
    current = snapshot(folder)
    if any(current[k] not in (BASE[k], TARGET[k]) for k in BASE):
        raise ValueError("later edit")
    for k in BASE:
        if current[k] == TARGET[k]:
            put(folder/k, record["backup"][k])
    assert snapshot(folder) == BASE


def refused(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected refusal")


def main():
    raw = (ROOT/"docs/settlement_cases.v1.json").read_bytes()
    suite = json.loads(raw)
    with TemporaryDirectory() as tmp:
        original, edited, dest = [Path(tmp)/name for name in ("original", "edited", "destination")]
        for folder in (original, edited, dest):
            folder.mkdir()
            for k, v in BASE.items():
                put(folder/k, v)
        data = snapshot(original)
        edits = propose(data)
        refused(lambda: preview(data, edits+edits[:1]))
        refused(lambda: preview(data, edits[1:]))
        refused(lambda: preview(data, [dict(edits[0], new="key = 250"), edits[1]]))
        for k, v in preview(data, edits).items():
            put(edited/k, v)
        refused(lambda: propose(snapshot(edited)))
        results = {}
        for case in suite["cases"]:
            uid = case["id"]
            rows = suite["inputs"][case["input"]]
            before, after = trial(original, rows), trial(edited, rows)
            want = case["expected"]
            expected = [want["status"], want["total_cents"], want["count"]]
            if case["identity"] == "receipt":
                assert before == expected
            if case["identity"] == "vendor_receipt" or uid in ("D01", "D07"):
                assert after == expected
            results[uid] = [before, after]
        assert results["D03"] == [["OK", 150, 2], ["OK", 250, 3]]
        assert trial(original, [["a","b","?"]]) == trial(edited, [["a","b","?"]]) == ["INVALID",None,None]
        assert snapshot(original) == BASE and snapshot(edited) == TARGET
        assert raw == (ROOT/"docs/settlement_cases.v1.json").read_bytes()
        token = approval(dest)
        refused(lambda: apply(dest, "cancelled"))
        put(dest/"policy.txt", "third party")
        refused(lambda: apply(dest, token))
        assert read(dest/"policy.txt") == "third party" and read(dest/"settle.py") == PROGRAM
        put(dest/"policy.txt", BASE["policy.txt"])
        crash = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                "interrupt", token], cwd=dest, timeout=10)
        assert crash.returncode == 83
        assert snapshot(dest) == dict(BASE, **{"settle.py":TARGET["settle.py"]})
        restore(dest)
        restore(dest)
        refused(lambda: apply(dest, token))
        other = Path(tmp)/"clean"
        other.mkdir()
        for k, v in BASE.items():
            put(other/k, v)
        refused(lambda: apply(other, token))
        apply(other, approval(other))
        assert snapshot(other) == TARGET
        assert trial(other, suite["inputs"]["cross"]) == ["OK",250,3]
        put(other/"policy.txt", "later change")
        refused(lambda: restore(other))
        assert read(other/"policy.txt") == "later change" and read(other/"settle.py") == TARGET["settle.py"]
        put(other/"policy.txt", TARGET["policy.txt"])
        restore(other)
        assert snapshot(dest) == snapshot(other) == snapshot(original) == BASE
        print("PATCH_OK", json.dumps(dict(before=hashes(BASE), after=hashes(TARGET),
              edits=edits, results=results, test_data=hashlib.sha256(raw).hexdigest(),
              lf_sha256=hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
              crlf_count=raw.count(b"\r\n"), crash=crash.returncode, restored=True, conflict_preserved=True)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)==3 and sys.argv[1]=="interrupt":
        apply(Path.cwd(), sys.argv[2], True)
    elif len(sys.argv)==1:
        main()
