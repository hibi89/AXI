"""AX ZERO narrative work tests, isolated from system-installed packages."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json,unittest,platform,time


if __name__=="__main__":
    start=time.perf_counter()
    suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"),pattern="test_zero_work*.py")
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    print("R001 "+json.dumps(dict(case="work_tests",os=sys.platform,python=platform.python_version(),
         tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
         skipped=len(result.skipped),ms=round((time.perf_counter()-start)*1000,3))))
    sys.exit(0 if result.testsRun and result.wasSuccessful() else 1)
