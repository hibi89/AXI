"""Create the application from only a pinned ZIP, not neighboring source files."""
from pathlib import Path
import hashlib
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from relay import call,main,ROOT


def prepare(folder):
    archive=ROOT/"packaging/AXI-6ada893.zip"
    expected="3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e"
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
    trusted=folder.parent/"준비"
    with zipfile.ZipFile(archive) as z:
        z.extractall(trusted)
    assert not (trusted/"build.py").exists()
    src=folder.parent/"검사 전"
    build=call([sys.executable,"-I","-B","portable.py",str(src),"--archive",str(archive),
                "--sha256",expected],cwd=trusted)
    assert build["status"]=="VERIFIED" and build["bundle"]==expected
    src.rename(folder)
    return build,trusted/"verify-portable.ps1"


if __name__=="__main__":
    main(sys.argv[1],prepare)
