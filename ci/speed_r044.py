"""The official 1.1 pyz. Model and selectors do not import a grading module."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from zero_domains44 import TEMPLATES,rows
from speed_r042 import main,archive,solve

DIST=ROOT/"zero-dist"/"1.1"/"AX-ZERO.zip"
ZIP="6af6dc84a3e85c5a8d5539fbf60a4d55ee043453717762c9b4e452e3e12100f3"


def translate(zero,q):
    from axi.zero_process import describe
    plan,stock,_=zero.parse_question(q)
    a=tuple(stock.values())[0]
    return f"Start with a = {a}. "+describe(plan.steps)+". What is the final integer? Original input: "+q


if __name__=="__main__":
    main(TEMPLATES,rows,DIST,ZIP,"axi-r044",translate)
