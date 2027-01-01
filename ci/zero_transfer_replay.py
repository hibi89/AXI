"""Offline replay of recorded Qwen3-4B responses and both generated chain panels."""
import json
import subprocess
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
CI=ROOT/"ci"


def run(tool,*args,env=None):
    result=subprocess.run([sys.executable,"-I","-B","-X","utf8",str(CI/tool),*args],cwd=ROOT,
                          capture_output=True,env=env,encoding="utf8",timeout=180)
    assert not result.returncode,(tool,result.stdout[-500:],result.stderr[-1400:])
    return [json.loads(line[5:]) for line in result.stdout.splitlines() if line.startswith("R001 ")]


def normalized(data):
    return [{k:v for k,v in row.items() if k!="os"} for row in data
            if row["case"] in ("frozen","transfer","control","complete")]


def main():
    assert __debug__
    for run_id,tool in [(53139118897,"grade_r042.py"),(53140906477,"grade_r044.py"),
                        (53142585441,"grade_r049.py")]:
        for name in ("win32","linux"):
            path=ROOT/"reports"/str(run_id)/(name+".jsonl")
            rows=run(tool,"--replay",str(path))
            assert rows[-1]["case"]=="complete"
            print("R001 "+json.dumps(dict(case="transfer_replay",run=run_id,source=name,
                        os=sys.platform,sha=rows[-1]["sha"],inputs=rows[-1]["inputs"])))
    with TemporaryDirectory() as tmp:
        outputs=Path(tmp)/"github.txt"
        env={**os.environ,"RUNNER_TEMP":tmp,"GITHUB_OUTPUT":str(outputs)}
        fresh=run("speed_r045.py",env=env)
        fingerprint=outputs.read_text(encoding="utf8").strip().split("=")[1]
        assert fingerprint==fresh[0]["sha"]
        fresh+=run("grade_r045.py",fingerprint,env=env)
        reference=ROOT/"reports"/"53141477904"/"chains.jsonl"
        data=[json.loads(line) for line in reference.read_bytes().splitlines()]
        assert len(normalized(data))==258 and normalized(data)==normalized(fresh)
        print("R001 "+json.dumps(dict(case="chain_replay",sha=fingerprint,os=sys.platform,
            tasks=fresh[-1]["tasks"],checked=fresh[-1]["afterC"])))

    with TemporaryDirectory() as tmp:
        outputs=Path(tmp)/"github.txt"
        env={**os.environ,"RUNNER_TEMP":tmp,"GITHUB_OUTPUT":str(outputs)}
        fresh=run("speed_r048.py",env=env)
        fingerprint=outputs.read_text(encoding="utf8").strip().split("=")[1]
        assert fingerprint==fresh[0]["sha"]
        fresh+=run("grade_r048.py",fingerprint,env=env)
        reference=ROOT/"reports"/"53142720354"
        items=[json.loads(line) for line in (reference/"controls.jsonl").read_bytes().splitlines()]
        assert len(items)==384
        for name in ("linux","win32"):
            raw=[json.loads(line) for line in (reference/(name+".jsonl")).read_bytes().splitlines()]
            start,end=normalized(raw)
            assert [start,*items,end]==normalized(fresh)
        print("R001 "+json.dumps(dict(case="control_replay",sha=fingerprint,os=sys.platform,
                    tasks=len(items),verified=fresh[0]["browser"],groups=fresh[-1]["groups"])))


if __name__=="__main__":
    main()
