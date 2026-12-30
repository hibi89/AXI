"""Run only the explicitly selected public synthetic research round."""
import datetime as dt
import sys
from pathlib import Path

if not __debug__ or dt.datetime.now(dt.timezone.utc) >= dt.datetime(2026,12,30,10,56,tzinfo=dt.timezone.utc):
    raise SystemExit("research window closed or assertions disabled")
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "ci"), str(root / "src")]
import axz_p105
axz_p105.run()

# Regression for run 52708721873

# Regression for run 52713998186

# Regression for run 52715215193

# Regression for run 52716813789

# Regression for run 52721383817

# Regression for run 52721477800

# Regression for run 52728505635

# Regression for run 52730165758

# Regression for run 52734231303
