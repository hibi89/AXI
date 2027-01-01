"""Development pilot and fixed 1.2 acceptance probe. No evaluation labels."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import os
import platform
import shutil
from tempfile import TemporaryDirectory
from axi.zero_work_model import proposal_prompt
from zero_work_development import CASES
from zero_work_caller import Caller
from speed_r008 import runtime,emit
from speed_r042 import archive

SHA="67f76a9fccca9bd1c50847dbea7d4e775211b5859145efcf0e4bb0344bf78b78"


def main():
    assert __debug__ and os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    emit("env",os=sys.platform,threads=4,cpu=os.cpu_count(),gpu="NOT_RUN",python=platform.python_version(),
         free_mb=shutil.disk_usage(ROOT).free//2**20,zip=SHA)
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        zero,_=archive(home,ROOT/"zero-dist"/"AX-ZERO.zip",SHA)
        for name,q,info in CASES:
            data="\n".join(",".join(str(z) for z in row) for row in zip(*info.values()))
            message=q+"\n"+",".join(info)+"\n"+data
            emit("base",name=name,old=zero.answer(q)["status"],message=zero.answer(message)["status"])
        if "--no-model" not in sys.argv:
            with runtime(home):
                for name,q,info in CASES:
                    model=Caller()
                    model.generate(proposal_prompt(q,info))
                    emit("draft",name=name,call=model.calls[0])
    emit("complete",os=sys.platform,cases=len(CASES))


if __name__=="__main__":
    main()
