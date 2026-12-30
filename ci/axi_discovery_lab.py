"""One explicitly selected cloud experiment. No scheduler."""
import datetime as dt
from pathlib import Path
import sys

if not __debug__ or dt.datetime.now(dt.timezone.utc)>=dt.datetime(2026,12,30,14,19,tzinfo=dt.timezone.utc):
    raise SystemExit("research window closed")
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/"ci"),str(root/"src")]
import axz_p112
axz_p112.run()
