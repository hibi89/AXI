"""Run the installed-source AX ZERO suite from a clean interpreter."""
import json, platform, shutil, sys, time, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"src"))
if __name__=="__main__":
    start=time.perf_counter()
    suite=unittest.defaultTestLoader.discover(str(root/"tests"),pattern="test_zero_lab_*.py")
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    print("R001 "+json.dumps(dict(case="unit",os=sys.platform,python=platform.python_version(),
          free_mb=shutil.disk_usage(root).free//1048576,tests=result.testsRun,
          failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
          seconds=round(time.perf_counter()-start,4))))
    sys.exit(0 if result.testsRun and result.wasSuccessful() else 1)
