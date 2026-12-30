"""Build a byte-stable zipapp from five fixed public source files, without overwriting."""
import hashlib
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipInfo,ZipFile,ZIP_STORED

SOURCES = ("axi_review.py","axi_window.py","axi_review_data.json","axi_window_example.json","axi_kit_main.py")


def build():
    root = Path(__file__).resolve().parent
    buffer = BytesIO()
    with ZipFile(buffer,"w") as z:
        for name in SOURCES:
            data = (root/name).read_bytes().replace(b"\r\n",b"\n")
            label = "__main__.py" if name=="axi_kit_main.py" else name
            info = ZipInfo(label,date_time=(2026,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644<<16
            info.compress_type = ZIP_STORED
            z.writestr(info,data)
    return buffer.getvalue()


if __name__=="__main__":
    output = Path("axi-review.pyz")
    if len(sys.argv)!=1:
        raise SystemExit("No arguments expected")
    data = build()
    try:
        with output.open("xb") as f:
            f.write(data)
    except FileExistsError:
        raise SystemExit("axi-review.pyz already exists. Preserved.")
    print(hashlib.sha256(data).hexdigest(),output.name)
