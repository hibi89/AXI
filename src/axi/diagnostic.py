"""Explicit offline diagnostic. The CLI owns this process and its temporary cwd."""
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from argparse import Namespace
from pathlib import Path

from .backend import solve_settlement
from .bench import utc, stamp
from .node import operate, write_package, bounded
from .registry import extract, verify, change
from .storage import safe_dir, execute, submit, report, publish, exclusive
from .task import canonical, digest, require, parse


def _host_memory():
    if sys.platform == "win32":
        from ctypes import wintypes

        class Status(ctypes.Structure):
            _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD),
                        ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                        ("remaining", ctypes.c_uint64 * 5)]

        status = Status()
        status.length = ctypes.sizeof(status)
        query = ctypes.WinDLL("kernel32.dll", winmode=0x800).GlobalMemoryStatusEx
        query.argtypes = [ctypes.POINTER(Status)]
        query.restype = wintypes.BOOL
        if not query(ctypes.byref(status)):
            raise OSError("memory probe")
        return status.total, status.available
    if sys.platform == "linux":
        values = {}
        with open("/proc/meminfo", "rt", encoding="ascii") as source:
            for line in source:
                if line.startswith(("MemTotal:", "MemAvailable:")):
                    name, number, unit = line.split()
                    if unit != "kB" or name in values:
                        raise ValueError("memory unit")
                    values[name] = int(number)*1024
        return values["MemTotal:"], values["MemAvailable:"]
    raise OSError("unsupported host")


def _workspace_disk():
    if os.name == "nt":
        root = Path.cwd().anchor
        if root.startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(root) not in (2, 3):
            raise OSError("not a local volume")
        free, total = ctypes.c_uint64(), ctypes.c_uint64()
        query = ctypes.WinDLL("kernel32.dll", winmode=0x800).GetDiskFreeSpaceExW
        query.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint64),
                          ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64)]
        query.restype = ctypes.c_int
        if not query(".", ctypes.byref(free), ctypes.byref(total), None):
            raise OSError("disk probe")
        return total.value, free.value
    usage = shutil.disk_usage(".")
    return usage.total, usage.free


def resource_snapshot():
    """Host observations only. Never start a subprocess, contact a server or infer GPU data."""
    def read(query):
        try:
            total, available = query()
            if type(total) is int and type(available) is int and 0 <= available <= total < 2**64 and total:
                return dict(status="MEASURED", total_bytes=total, available_bytes=available)
        except (OSError, KeyError, ValueError, OverflowError, TypeError, AttributeError, ctypes.ArgumentError):
            pass
        return dict(status="UNMEASURED", total_bytes=None, available_bytes=None)
    return dict(host_ram=read(_host_memory), workspace_disk=read(_workspace_disk),
                vram=dict(status="UNMEASURED", total_bytes=None, available_bytes=None))


def peak_bytes():
    if sys.platform == "linux":
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    if os.name != "nt":
        return None
    from ctypes import wintypes
    class Memory(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                    ("peak", ctypes.c_size_t), ("remaining", ctypes.c_size_t * 7)]
    counters = Memory()
    counters.size = ctypes.sizeof(counters)
    library = ctypes.WinDLL("psapi.dll", winmode=0x800)
    if not library.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), counters.size):
        return None
    return counters.peak


def _gpu_tool():
    if os.name == "nt":
        path = ctypes.create_unicode_buffer(32768)
        count = ctypes.windll.kernel32.GetSystemDirectoryW(path, len(path))
        if 0 < count < len(path):
            return Path(path.value) / "nvidia-smi.exe"
    elif sys.platform == "linux":
        return Path("/usr/bin/nvidia-smi")
    return None


def _gpu_rows(raw):
    import csv
    import io
    if len(raw) > 32768:
        raise ValueError("GPU output limit")
    rows = []
    for row in csv.reader(io.StringIO(raw.decode("utf-8")),strict=True,skipinitialspace=True):
        if len(row) != 5 or len(rows) >= 64:
            raise ValueError("GPU row count")
        name, driver, *values = [v.strip(" ") for v in row]
        if (not 1 <= len(name) <= 128 or not name.isprintable() or name.upper() in ("N/A","[N/A]")
                or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,4}",driver)
                or not all(re.fullmatch(r"[0-9]{1,9}",v) for v in values)):
            raise ValueError("GPU fields")
        total,used,free = map(int, values)
        if not (total > 0 and used+free <= total):
            raise ValueError("GPU counters")
        rows.append(dict(name=name,driver=driver,total_mib=total,used_mib=used,free_mib=free))
    if not rows:
        raise ValueError("GPU not reported")
    return rows


def gpu_observation():
    """One explicit observation per request. Never search the workspace or PATH."""
    import csv
    missing = dict(status="UNMEASURED",devices=[])
    try:
        tool = _gpu_tool()
        if not tool or not tool.is_file():
            return dict(missing,reason="tool_missing")
        raw = subprocess.check_output(
            [str(tool),"--query-gpu=name,driver_version,memory.total,memory.used,memory.free",
             "--format=csv,noheader,nounits"], cwd=tool.parent, timeout=5,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return dict(missing,reason="timeout")
    except (OSError,ValueError,subprocess.SubprocessError,ctypes.ArgumentError):
        return dict(missing,reason="query_failed")
    try:
        return dict(status="MEASURED",devices=_gpu_rows(raw))
    except (ValueError,csv.Error):
        return dict(missing,reason="invalid_output")


def gpu_snapshot():
    readings = gpu_observation()["devices"]
    return [{k:v for k,v in row.items() if k != "free_mib"} for row in readings] or None


def gpu_resources(resources, observation):
    """Keep the summary unassigned when there is more than one device."""
    vram = dict(status="UNMEASURED",total_bytes=None,available_bytes=None)
    if observation["status"] == "MEASURED" and len(observation["devices"]) == 1:
        row = observation["devices"][0]
        vram = dict(status="MEASURED",total_bytes=row["total_mib"] << 20,available_bytes=row["free_mib"] << 20)
    return dict(resources,vram=vram)


def synthetic():
    return json.loads("{\n  \"task_id\": \"demo\",\n  \"family\": \"backend.settlement\",\n  \"objective\": \"settlement.v1\",\n  \"requirements\": [\n    {\n      \"id\": \"R1\",\n      \"text\": \"settlement.v1\",\n      \"weight\": 100,\n      \"critical\": true,\n      \"acceptance_ref\": \"settlement.v1\"\n    }\n  ],\n  \"input_refs\": [],\n  \"constraints\": {\n    \"offline\": true,\n    \"budget\": 2,\n    \"allowed_paths\": [\n      \"out/result.json\"\n    ]\n  },\n  \"output_schema\": {\n    \"path\": \"out/result.json\",\n    \"type\": \"object\"\n  },\n  \"environment_fingerprint\": \"cpu\",\n  \"risk_class\": \"synthetic\",\n  \"evaluator_version\": \"settlement.v1\",\n  \"approved_capabilities\": [\n    \"scratch-write\"\n  ],\n  \"case\": {\n    \"identity\": \"receipt\",\n    \"conflict\": \"hold\",\n    \"rows\": [\n      {\n        \"vendor\": \"shop\",\n        \"receipt\": \"A\",\n        \"cents\": 100\n      },\n      {\n        \"vendor\": \"shop\",\n        \"receipt\": \"A\",\n        \"cents\": 100\n      },\n      {\n        \"vendor\": \"shop\",\n        \"receipt\": \"B\",\n        \"cents\": 50\n      }\n    ]\n  }\n}")


def sample():
    task = synthetic()
    cold = submit(task)
    start = time.perf_counter_ns()
    first = execute(cold, solve_settlement)
    cold_ns = time.perf_counter_ns() - start
    start = time.perf_counter_ns()
    item = extract(cold, "compact.v2")
    name = item["node"]
    require(verify(name, 1)["state"] == "validated", "candidate validation")
    change(name, 1, "promote", "isolated synthetic diagnostic")
    package = Path(write_package(name)["file"])
    prepare_ns = time.perf_counter_ns() - start
    timings = []
    reused = []
    expected = digest({"status": "OK", "total_cents": 150, "count": 2})
    require(first["events"][-1]["detail"]["artifact"] == expected, "cold mismatch")
    for _ in range(2):
        run = submit(task)
        start = time.perf_counter_ns()
        result = operate(Namespace(file=package, run_id=run, op="run"))
        timings.append(time.perf_counter_ns()-start)
        require(result["events"][-1]["detail"]["artifact"] == expected, "warm mismatch")
        reused.append(sum(bool(step["reused_run"]) for step in result["events"][-2]["detail"]["steps"]))
    require(reused == [0, 3], "checkpoint mismatch")
    require(report(run) == result, "ledger reopen")
    return dict(cold_ns=cold_ns, preparation_ns=prepare_ns, first_node_ns=timings[0],
                warm_node_ns=timings[1], restored_steps=reused[1], ledger_reopen=True,
                output_sha256=expected, expected_total=150, model_calls=0)


def save(target, name, data):
    stage = target / (uuid.uuid4().hex + ".part")
    publish(target, stage.name, data)
    try:
        if os.name == "nt":
            os.rename(stage, target / name)
        else:
            os.link(stage, target / name)
    finally:
        stage.unlink(missing_ok=True)


def diagnose(seconds=0, resume=None):
    require(type(seconds) is int and 0 <= seconds <= 28800, "duration range")
    require(not resume or not seconds, "resume uses original duration")
    origin = Path.cwd()
    run = resume if resume is not None else uuid.uuid4().hex
    require(type(run) is str and re.fullmatch("[0-9a-f]{32}", run), "diagnostic ID")
    root = safe_dir(safe_dir(Path(".axi")) / "diagnostics")
    target = root / run
    if resume is None:
        target.mkdir(mode=0o700)
    else:
        require(target.is_dir(), "unknown session")
        safe_dir(target)
    profile = dict(system=platform.system(), release=platform.release(), python=sys.version.split()[0],
                   architecture=platform.machine(), cpus=os.cpu_count(), diagnostic="synthetic.v1",
                   task=digest(synthetic()))
    with exclusive(run):
        if resume is None:
            save(target, "manifest.json", canonical(dict(profile=profile, seconds=seconds,
                    started=stamp(utc()), gpu=gpu_snapshot())).encode())
        manifest = parse(bounded(target / "manifest.json", 65536))
        require(manifest["profile"] == profile, "diagnostic environment changed")
        seconds = manifest["seconds"]
        require(type(seconds) is int and 0 <= seconds <= 28800, "invalid duration")
        records = sorted(target.glob("sample-*.json"))
        elapsed = 0
        failures = 0
        for i, path in enumerate(records):
            require(path.name == f"sample-{i:05}.json", "sample gap")
            row = parse(bounded(path, 65536))
            require(row["status"] in ("PASS", "FAILED") and row["sequence"] == i and row["elapsed"] >= elapsed, "sample order")
            elapsed = row["elapsed"]
            failures += int(row["status"] == "FAILED")
        i = len(records)
        base, epoch = elapsed, time.monotonic()
        status = "FINISHED"
        try:
            while i == 0 or elapsed < seconds:
                if shutil.disk_usage(target).free < 128 * 1024 * 1024:
                    status = "DISK_HOLD"
                    break
                if i >= 3000:
                    status = "LIMIT_HOLD"
                    break
                if i:
                    time.sleep(min(10, seconds-elapsed))
                row = dict(sequence=i, at=stamp(utc()), status="FAILED")
                try:
                    with tempfile.TemporaryDirectory(dir=target.resolve()) as tmp:
                        try:
                            os.chdir(tmp)
                            row.update(sample())
                        finally:
                            os.chdir(origin)
                    row.update(status="PASS", process_peak_bytes=peak_bytes(), gpu=gpu_snapshot())
                except Exception as exc:
                    failures += 1
                    row.update(error=type(exc).__name__)
                elapsed = base + time.monotonic() - epoch
                row["elapsed"] = elapsed
                save(target, f"sample-{i:05}.json", canonical(row).encode())
                i += 1
                if row["status"] == "FAILED":
                    status = "FAILED"
                    break
        except KeyboardInterrupt:
            status = "INTERRUPTED"
        return dict(run_id=run, directory=str(target), samples=i, failures=failures,
                    status="FAILED" if failures else status, elapsed=elapsed,
                    gpu_scope="device snapshots only", model="NOT_RUN", hardware_acceptance="NOT_RUN")
