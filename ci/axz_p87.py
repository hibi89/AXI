"""No trust on removable media. Reconstruct from local examples, never import a foreign plan."""
from contextlib import chdir
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
from axz_p77 import contract,NAMES,BOUNDS,sample,select,challenge
from axz_p78 import cases
from axz_p86 import learn,replay
from axz_p64 import emit
from axi import node
from axi.task import digest


def local(bounds):
    names = NAMES[0]
    expr = select(names,challenge(names,bounds))
    checks,_ = cases("count",names,bounds)
    return learn(contract(names,bounds),expr,checks)


def safety(path):
    before = node.preflight(path)
    assert before["status"]=="HOLD" and before["execution"]=="NOT_RUN" and before["model_calls"]==0
    return before["reason"]


def run():
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for d in ("A","휴대 사본","B"):
            (root/d).mkdir()
        evidence = []
        for i,bounds in enumerate(BOUNDS):
            media = root/"휴대 사본"/f"case_{i}.axnode"
            meta = Path(str(media)+".axi.json")
            with chdir(root/"A"):
                name,v,p = local(bounds)
                assert node.preflight(Path(p))["status"]=="MATCH"
                shutil.copyfile(p,media)
                shutil.copyfile(str(p)+".axi.json",meta)
            source = media.read_bytes()
            extra = meta.read_bytes()
            with chdir(root/"B"):
                before = safety(media)
                meta.unlink()
                missing = safety(media)
                assert missing=="missing_metadata"
                meta.write_bytes(extra)
                media.write_bytes(source[:-1]+bytes([source[-1]^1]))
                corrupt = safety(media)
                assert corrupt=="invalid_envelope"
                media.write_bytes(source)
                # Build another package with receiver-owned checks. Nothing from media is executed.
                new,version,owned = local(bounds)
                assert (new,version)==(name,v)
                assert Path(owned).read_bytes()==source
                assert Path(owned+".axi.json").read_bytes()!=extra
                after = safety(media)
                assert node.preflight(Path(owned))["status"]=="MATCH"
                replay((new,version,owned,bounds))
                assert media.read_bytes()==source and meta.read_bytes()==extra
                evidence.append([i,before,missing,corrupt,after])
        emit(method="portable_approval",tested=4,missed=0,rows=evidence,local_replay=16,local_denials=8)
