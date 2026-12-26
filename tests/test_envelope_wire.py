"""Five opaque sectors from the published v0.1 layout. No POC opcode assignments."""
from argparse import Namespace
from contextlib import chdir
import hashlib
import json
import os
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
            vectors = json.loads(Path(__file__).with_name("envelope_vectors.json").read_bytes())
            for lang,names in (("en",EN),("ko",KO)):
                raw = encode(names)
                fixed = vectors[lang]
                self.assertEqual(raw, bytes.fromhex(fixed["hex"]))
                self.assertEqual(sha(raw).hex(),fixed["sha"])
                entries = read_layout(raw)
                self.assertEqual(entries,fixed["entries"])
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
                self.assertEqual(accepted, ["inspect","validate"])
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
            self.assertEqual(sha(raw).hex(), "2fdc99d592ad2c239e2b69e71fb87db91558bc07bd7ebbe76a49ae3488a4bc2e")
            layout = read_layout(raw)
            self.assertEqual(list(layout),["control","rules"])
            result = operate(Namespace(op="run",file=path,run_id=submit(task)))["events"]
            self.assertEqual(result[-1]["detail"]["artifact"],expected)
            self.assertEqual(result[-2]["detail"]["model_calls"],0)
            print("WIRE_APPROVED",json.dumps(dict(sha=sha(raw).hex(),artifact=expected,
                  bytes=len(raw),entries=layout)),flush=True)

    def test_read_only(self):
        from axi.node import Container, operate, pack, preflight
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            path = Path("한글.axnode")
            original = encode(KO)
            path.write_bytes(original)
            with self.assertRaises(ValueError):
                Container(original)
            with self.assertRaises(ValueError):
                pack([(KO[0],1,b"{}")])
            with self.assertRaises(ValueError):
                operate(Namespace(op="run",file=path,run_id="0"*32))
            held = preflight(path)
            self.assertEqual((held["status"],held["execution"],held["model_calls"]),("HOLD","NOT_RUN",0))
            self.assertEqual(path.read_bytes(),original)
            self.assertFalse(Path(".axi").exists())

    def test_limits(self):
        import unicodedata
        from axi.node import Container
        def inspect(name):
            return Container(encode((name,)+KO[1:]),inspection=True).verify()
        for name in ("가"*26+"a1","A"*80,"힣","설정_1-A"):
            self.assertEqual(len(inspect(name)),64)
        for name in ("가"*27, "A"*81, b"\xff", b"\xea\xb0", "", "읽기",
                     unicodedata.normalize("NFD","읽기"),"제어\n", "문서\u202e", "한\x00글",
                     "문/서", "문\\서", "../자료", "a:b", "1단계", "한 글", "한", "한＿글"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inspect(name)

    def test_index_vs_payload(self):
        from axi.node import operate
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            path = Path("시험.axnode")
            raw = encode(KO)
            damaged = bytearray(raw)
            damaged[64] ^= 1
            path.write_bytes(damaged)
            self.assertFalse(operate(Namespace(op="inspect", file=path))["payloads_verified"])
            with self.assertRaisesRegex(ValueError,"payload hash"):
                operate(Namespace(op="validate",file=path))
            path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            for action in ("inspect","validate"):
                with self.assertRaisesRegex(ValueError,"index hash"):
                    operate(Namespace(op=action,file=path))

    @unittest.skipUnless(os.name=="nt" or os.environ.get("DISPLAY"),"requires desktop")
    def test_hangul_window(self):
        from unittest.mock import patch
        from axi.ui import Desk,tk
        from desktop_support import desktop_window
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            desk = Desk(desktop_window(self,tk))
            self.addCleanup(desk.worker.shutdown)
            path = Path("목차.axnode")
            path.write_bytes(encode(KO))
            with patch("axi.ui.filedialog.askopenfilename",return_value=str(path)):
                desk.inspect()
            self.assertEqual(json.loads(desk.view.get("1.0","end")),read_layout(encode(KO)))
