"""Frozen in-memory reader from AXI 3fd86dcb476ab08ddb6e46ae949717ca1e5ac7d0."""
import hashlib
import re
import struct
from axi.task import require

HEADER = struct.Struct("<8sHHIQQ32s")
ENTRY = struct.Struct("<16sBBHQQ32sH")
MAGIC = b"AXNODE1\0"
MAX_SIZE = 64 << 20
MAX_SECTOR = 10 << 20
VERSION = (0, 1)


def sha(data):
    return hashlib.sha256(data).digest()


class Container:
    def __init__(self, data, *, inspection=False):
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
        # Only read-only views accept composed Hangul syllables. Both alphabets
        # are NFC-stable, with no combining marks or decomposed jamo allowed.
        pattern = (r"[A-Za-z가-힣][A-Za-z가-힣0-9_-]*" if inspection
                   else r"[A-Za-z][A-Za-z0-9_-]*")
        pos = 0
        for _ in range(count):
            require(pos + ENTRY.size <= size, "entry truncated")
            uid, kind, flags, reserved, start, length, checksum, width = ENTRY.unpack_from(index, pos)
            pos += ENTRY.size
            require(1 <= width <= 80 and pos + width <= size, "name bounds")
            name = index[pos:pos + width].decode("utf8")
            pos += width
            require(re.fullmatch(pattern, name)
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


def bounded(path, limit):
    import stat
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= limit
            and not getattr(info, "st_file_attributes", 0) & 1024, "unsafe package file")
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    require(len(raw) <= limit, "oversize")
    return raw


