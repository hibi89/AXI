"""The official 1.2 pyz. Model and selectors do not import a grading module."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from zero_domains49 import TEMPLATES,rows
from speed_r042 import main,archive,solve

DIST=ROOT/"zero-dist"/"AX-ZERO.zip"
ZIP="67f76a9fccca9bd1c50847dbea7d4e775211b5859145efcf0e4bb0344bf78b78"


def translate(zero,q):
    from axi.zero_process import describe
    plan,stock,_=zero.parse_question(q)
    a=tuple(stock.values())[0]
    return f"Start with a = {a}. "+describe(plan.steps)+". What is the final integer? Original input: "+q


if __name__=="__main__":
    main(TEMPLATES,rows,DIST,ZIP,"axi-r049",translate)
