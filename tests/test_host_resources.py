"""Bound OS observations to host RAM and the current workspace volume."""
import ctypes
import json
import os
import shutil
import sys
import unittest
from unittest.mock import patch

from axi import diagnostic


def independent_ram_total():
    if sys.platform == "linux":
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    from ctypes import wintypes
    class Perf(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("pages", ctypes.c_size_t * 10),
                    ("counts", wintypes.DWORD * 3)]
    info = Perf()
    info.size = ctypes.sizeof(info)
    if not ctypes.WinDLL("psapi.dll", winmode=0x800).GetPerformanceInfo(ctypes.byref(info), info.size):
        raise OSError("independent memory check")
    return info.pages[3]*info.pages[9]


def check_reading(case, sample):
    case.assertEqual(set(sample), {"host_ram","workspace_disk","vram"})
    for name in ("host_ram", "workspace_disk"):
        value = sample[name]
        case.assertEqual(set(value), {"status","total_bytes","available_bytes"})
        case.assertTrue(all(type(value[k]) is int for k in ("available_bytes","total_bytes")))
        case.assertEqual(value["status"], "MEASURED")
        case.assertGreater(value["total_bytes"], 0)
        case.assertGreaterEqual(value["available_bytes"], 0)
        case.assertLessEqual(value["available_bytes"], value["total_bytes"])
    case.assertEqual(sample["host_ram"]["total_bytes"], independent_ram_total())
    case.assertEqual(sample["workspace_disk"]["total_bytes"], shutil.disk_usage(".").total)
    case.assertEqual(sample["vram"], dict(status="UNMEASURED", total_bytes=None, available_bytes=None))
    case.assertNotIn(json.dumps(os.getcwd()), json.dumps(sample))
    import socket
    case.assertNotIn(json.dumps(socket.gethostname()), json.dumps(sample))


class Resources(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_native(self):
        with patch("subprocess.Popen", side_effect=AssertionError("external tool")), \
                patch("socket.socket", side_effect=AssertionError("network")):
            values = diagnostic.resource_snapshot()
        check_reading(self, values)
        print("HOST_OBSERVATION", json.dumps(values), flush=True)

    def test_inconsistent_or_missing(self):
        for pair in [(0,0), (1,-1), (1,2), (True,0), (2,False), (1<<64,1), None]:
            with patch.object(diagnostic, "_host_memory", return_value=pair), \
                    patch.object(diagnostic, "_workspace_disk", return_value=(42,0)):
                sample = diagnostic.resource_snapshot()
                self.assertEqual(sample["host_ram"]["status"], "UNMEASURED")
                self.assertEqual(sample["workspace_disk"]["available_bytes"], 0)
        with patch.object(diagnostic, "_host_memory", return_value=(42,12)), \
                patch.object(diagnostic, "_workspace_disk", side_effect=PermissionError("private")):
            sample = diagnostic.resource_snapshot()
            self.assertEqual(sample["workspace_disk"]["status"], "UNMEASURED")
            self.assertEqual(sample["host_ram"]["available_bytes"], 12)
            self.assertNotIn("private", json.dumps(sample))

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop")
    def test_refresh(self):
        from contextlib import chdir
        from tempfile import TemporaryDirectory
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        self.enterContext(chdir(self.enterContext(TemporaryDirectory())))
        gib = 1 << 30
        with patch.object(diagnostic, "_host_memory", side_effect=[(16*gib,7*gib), PermissionError()]), \
                patch.object(diagnostic, "_workspace_disk", side_effect=[(40*gib,0),(40*gib,2*gib)]):
            desk = Desk(desktop_window(self, tk))
            self.addCleanup(desk.worker.shutdown)
            first = desk.resources.get()
            self.assertIn("RAM  7.00 / 16.00", first)
            self.assertIn("디스크  0.00 / 40.00", first)
            self.assertIn("VRAM  미측정", first)
            desk.buttons["새로고침"].invoke()
            self.assertIn("RAM  미측정", desk.resources.get())
            self.assertIn("디스크  2.00 / 40.00", desk.resources.get())
