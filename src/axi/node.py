"""AXI subset of the documented AXNODE envelope; inspect never invokes a payload."""
import hashlib
import re
import struct
import uuid

from .task import canonical, digest, parse, require

HEADER = struct.Struct("<8sHHIQQ32s")
ENTRY = struct.Struct("<16sBBHQQ32sH")
MAGIC = b"AXNODE1\0"
MAX_SIZE = 64 << 20
MAX_SECTOR = 10 << 20
VERSION = (0, 1)


def sha(data):
    return hashlib.sha256(data).digest()


def pack(sectors):
    require(1 <= len(sectors) <= 64, "count")
    payload = bytearray()
    index = bytearray()
    for name, kind, data in sectors:
        require(type(data) is bytes and 0 < len(data) <= MAX_SECTOR, "sector size")
        require(kind in (1, 2, 3) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", name), "sector")
        key = uuid.uuid5(uuid.NAMESPACE_URL, "axi:sector:" + name).bytes
        index.extend(ENTRY.pack(key, kind, 0, 0, HEADER.size + len(payload), len(data),
                                sha(data), len(name)))
        index.extend(name.encode())
        payload.extend(data)
        require(len(payload) + len(index) + HEADER.size <= MAX_SIZE, "container size")
    result = HEADER.pack(MAGIC, *VERSION, len(sectors), HEADER.size + len(payload),
                         len(index), sha(index)) + payload + index
    Container(result).verify()
    return result


class Container:
    def __init__(self, data):
        require(type(data) is bytes and HEADER.size <= len(data) <= MAX_SIZE, "file size")
        magic, major, minor, count, offset, size, expected = HEADER.unpack_from(data)
        require(magic == MAGIC and (major, minor) == VERSION and 1 <= count <= 64, "header")
        require(HEADER.size <= offset and offset + size == len(data)
                and count * ENTRY.size <= size <= count * (ENTRY.size + 80), "index bounds")
        index = data[offset:]
        require(sha(index) == expected, "index hash")
        self.data = data
        self.entries = {}
        self.loaded = []
        ids = set()
        spans = []
        pos = 0
        for _ in range(count):
            require(pos + ENTRY.size <= size, "entry truncated")
            uid, kind, flags, reserved, start, length, checksum, width = ENTRY.unpack_from(index, pos)
            pos += ENTRY.size
            require(1 <= width <= 80 and pos + width <= size, "name bounds")
            name = index[pos:pos + width].decode("utf8")
            pos += width
            require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", name)
                    and name not in self.entries and uid not in ids, "name or id")
            require(kind in (1, 2, 3) and not flags and not reserved, "unsupported flags")
            require(HEADER.size <= start and 0 < length <= MAX_SECTOR and start + length <= offset,
                    "payload bounds")
            ids.add(uid)
            spans.append((start, start + length))
            self.entries[name] = dict(kind=kind, offset=start, size=length, sha256=checksum.hex())
        require(pos == size and sum(e["kind"] == 1 for e in self.entries.values()) == 1, "control")
        cursor = HEADER.size
        for start, end in sorted(spans):
            require(start == cursor, "gap or overlap")
            cursor = end
        require(cursor == offset, "unindexed bytes")

    def load(self, name, kind):
        entry = self.entries.get(name)
        require(entry and entry["kind"] == kind, "sector type")
        start = entry["offset"]
        raw = self.data[start:start + entry["size"]]
        require(sha(raw).hex() == entry["sha256"], "payload hash")
        self.loaded.append(name)
        return raw

    def verify(self):
        for name, entry in self.entries.items():
            self.load(name, entry["kind"])
        return sha(self.data).hex()


def export(body):
    # AXI-specific routing metadata is external. No new binary opcode numbers.
    if body["family"] == "backend.transform":
        control = {"profile": "axi-transform-v1", "entry": "expression"}
        data = pack([("control", 1, canonical(control).encode()),
                     ("expression", 3, canonical(body["plan"]).encode())])
        return data, dict(node=body["node"], version=body["version"], source_sha256=digest(body),
                          binary_sha256=sha(data).hex(), effect="pure", evaluator=body["evaluator"])
    control = {"profile": "axi-settlement-v1", "entry": "settle", "resource": "rules"}
    from .graph import graph
    control["graph"] = graph(body.get("strategy", "split.v1"))
    data = pack([("control", 1, canonical(control).encode()),
                 ("rules", 3, canonical(body["plan"]).encode())])
    sidecar = {"node": body["node"], "version": body["version"],
               "source_sha256": sha(canonical(body).encode()).hex(),
               "binary_sha256": sha(data).hex(), "effect": "pure",
               "identity": body["identity"], "evaluator": body["evaluator"]}
    return data, sidecar


def resolve(data, metadata, approved):
    # External files cannot grant trust. Rebuild both bindings from an active local version.
    expected_data, expected_meta = export(approved)
    require(sha(data) == sha(expected_data) and canonical(metadata) == canonical(expected_meta),
            "untrusted package")
    container = Container(data)
    control = parse(container.load("control", 1))
    if approved["family"] == "backend.transform":
        require(control["profile"] == "axi-transform-v1", "unsupported profile")
        return parse(container.load(control["entry"], 3)), control
    require(control["profile"] == "axi-settlement-v1", "unsupported profile")
    return parse(container.load(control["resource"], 3)), control


def bounded(path, limit):
    import stat
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= limit
            and not getattr(info, "st_file_attributes", 0) & 1024, "unsafe package file")
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    require(len(raw) <= limit, "oversize")
    return raw


def write_package(name, expected_version=None):
    from pathlib import Path
    from .registry import search
    from .storage import safe_dir, publish

    matches = [v for v in search(name) if v["node"] == name and v["status"] == "promoted"]
    require(len(matches) == 1, "no promoted version")
    body = matches[0]
    require(expected_version is None or body["version"] == expected_version, "active version changed")
    del body["status"], body["sha256"]
    data, meta = export(body)
    root = safe_dir(safe_dir(Path(".axi")) / "experiences")
    folder = root / uuid.uuid4().hex
    folder.mkdir(mode=0o700)
    filename = "backend.axnode"
    publish(folder, filename, data)
    publish(folder, filename + ".axi.json", canonical(meta).encode())
    return {"file": str(folder / filename), "metadata": meta}


def operate(args):
    from .backend import check_contract
    from .graph import run_graph
    from .registry import route
    from .storage import execute

    if args.op == "export":
        return write_package(args.name)
    data = bounded(args.file, MAX_SIZE)
    container = Container(data)
    if args.op == "inspect":
        return {"entries": container.entries, "payloads_verified": False}
    if args.op == "validate":
        return {"envelope_sha256": container.verify(), "trust": "UNASSESSED"}
    require(args.op == "run", "operation")
    sidecar = args.file.with_name(args.file.name + ".axi.json")
    meta = parse(bounded(sidecar, 65536))

    def solve(task):
        if task["family"] == "backend.transform":
            from .transform import lookup, run
            approved = lookup(task)
            if approved is None:
                raise PermissionError("unapproved transform")
            plan, _ = resolve(data, meta, approved)
            require(plan == approved["plan"], "program mismatch")
            value, metrics = run(task, approved=approved)
            metrics["lock"] = meta
            return value, metrics
        check_contract(task)
        body = route(task)
        if body is None:
            raise PermissionError("missing active local experience")
        plan, control = resolve(data, meta, body)
        value, steps = run_graph(args.run_id, task, plan, control, meta)
        return value, {"route": "AXNODE", "model_calls": 0, "plan": plan,
                       "decision": value["status"], "lock": meta, "steps": steps}
    return execute(args.run_id, solve, resume=getattr(args, "resume", False), lock=meta)
