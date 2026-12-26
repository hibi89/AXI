"""Five opaque sectors from the published v0.1 layout. No POC opcode assignments."""
from argparse import Namespace
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

EN = ("control","load","sum","report","data")
KO = ("제어","읽기","합계","보고서","자료")
BLOBS = (b'{"fixture":"envelope-only"}', b"opaque-1", b"opaque-2", b"opaque-3",
         b"amount\n100\n150\n100\n")
KINDS = (1,2,2,2,3)


def sha(raw):
    return hashlib.sha256(raw).digest()


def encode(names):
    """Independent writer using fixed numeric widths and byte order."""
    def le(n, width):
        return n.to_bytes(width, "little")
    body, index = bytearray(), bytearray()
    for pos, (name, kind, payload) in enumerate(zip(names, KINDS, BLOBS, strict=True), 1):
        raw = name if type(name) is bytes else name.encode("utf8")
        index.extend(le(pos,16)+bytes([kind,0,0,0])+le(64+len(body),8)+le(len(payload),8))
        index.extend(sha(payload)+le(len(raw),2)+raw)
        body.extend(payload)
    return (b"AXNODE1\0"+le(0,2)+le(1,2)+le(5,4)+le(64+len(body),8)
            + le(len(index),8)+sha(index)+body+index)


def read_layout(raw):
    """Cross-check offsets and sector digests without using the production parser."""
    def n(offset, size):
        return int.from_bytes(raw[offset:offset+size], "little")
    if raw[:12] != b"AXNODE1\0\0\0\1\0":
        raise ValueError("version")
    end = n(16,8)
    if end+n(24,8)!=len(raw) or raw[32:64]!=sha(raw[end:]):
        raise ValueError("index")
    pos, cursor, result = end, 64, {}
    for _ in range(n(12,4)):
        start, size, width = n(pos+20,8), n(pos+28,8), n(pos+68,2)
        name = raw[pos+70:pos+70+width].decode()
        payload = raw[start:start+size]
        if start!=cursor or len(payload)!=size or sha(payload)!=raw[pos+36:pos+68] or name in result:
            raise ValueError("sector")
        result[name] = dict(kind=raw[pos+16], offset=start, size=size, sha256=sha(payload).hex())
        pos += 70+width
        cursor += size
    if pos!=len(raw) or cursor!=end:
        raise ValueError("layout")
    return result


class Envelope(unittest.TestCase):
    def test_wire(self):
        from axi.node import operate
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            for lang,names in (("en",EN),("ko",KO)):
                raw = encode(names)
                entries = read_layout(raw)
                self.assertEqual(list(entries),list(names))
                path = Path(lang+".axnode")
                path.write_bytes(raw)
                accepted = []
                for action in ("inspect","validate"):
                    try:
                        result = operate(Namespace(op=action,file=path))
                    except ValueError:
                        continue
                    if action=="inspect":
                        self.assertEqual(result,dict(entries=entries,payloads_verified=False))
                    else:
                        self.assertEqual(result,dict(envelope_sha256=sha(raw).hex(),trust="UNASSESSED"))
                    accepted.append(action)
                print("WIRE_CASE",json.dumps(dict(lang=lang,bytes=len(raw),sha=sha(raw).hex(),
                      actions=accepted,entries=entries,hex=raw.hex())),flush=True)
                self.assertEqual(accepted, ["inspect","validate"] if lang=="en" else [])
            self.assertFalse(Path(".axi").exists())

    def test_approved_export(self):
        from axi.backend import solve_settlement
        from axi.node import operate, write_package
        from axi.registry import change, extract, verify
        from axi.storage import execute, submit
        task = json.loads((Path(__file__).resolve().parents[1]/"fixtures/settlement.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            seed = submit(task)
            expected = execute(seed,solve_settlement)["events"][-1]["detail"]["artifact"]
            key = extract(seed)["node"]
            verify(key,1)
            change(key,1,"promote","fixture")
            path = Path(write_package(key)["file"])
            raw = path.read_bytes()
            layout = read_layout(raw)
            self.assertEqual(list(layout),["control","rules"])
            result = operate(Namespace(op="run",file=path,run_id=submit(task)))["events"]
            self.assertEqual(result[-1]["detail"]["artifact"],expected)
            self.assertEqual(result[-2]["detail"]["model_calls"],0)
            print("WIRE_APPROVED",json.dumps(dict(sha=sha(raw).hex(),artifact=expected,
                  bytes=len(raw),entries=layout)),flush=True)
