"""One explicit cloud test of the opt-in model download and frozen client restart."""
import sys,os,subprocess,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.desk_kit import prepare,PACKS,present

def main():
    assert __debug__ and os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp)/"한글 모델"
        kit=home/"models"
        prepare(kit,lambda m:None)
        assert present(kit)
        print("R001 "+json.dumps(dict(case="kit_ready",os=sys.platform,sha=[p[1][2] for p in PACKS])))
        report=home/"check.json"
        if os.name=="nt":
            base=Path(os.environ["LOCALAPPDATA"])/"IL-LABS"/"AXI"
            app,=base.glob("App-0.9-*/AXI.exe")
            command=[str(app)]
        else:
            sys.path.insert(0,str(ROOT/"packaging"))
            from desk_build import package
            app=home/"AXI.pyz"
            app.write_bytes(package()["AXI.pyz"])
            command=[sys.executable,"-I","-B","-X","utf8",str(app)]
        done=subprocess.run(command+["--check-local",str(home),str(report)],cwd=home,timeout=590)
        if report.exists():print("R001 "+json.dumps(json.loads(report.read_bytes())))
        done.check_returncode()
        assert json.loads(report.read_bytes())["case"]=="kit_pass"
        binary=kit/PACKS[0][0]
        with binary.open("r+b") as f:f.write(b"xx")
        from axi.desk_kit import checked
        try:checked(binary,PACKS[0][1])
        except ValueError:pass
        else:raise AssertionError("corrupted kit accepted")
        print('R001 {"case":"kit_rejected_corruption"}')

if __name__=="__main__":main()
