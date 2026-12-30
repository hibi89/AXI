"""Frozen transfer assessment. Identical implementation, different public project families."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p111 import trial,launch


def run():
    launch(__file__,620)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    trial("transfer",3,11201)
