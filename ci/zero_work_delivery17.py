"""Check the immutable public download paths, anonymously. Never execute network data."""
import hashlib,json
from pathlib import Path
import sys
import urllib.request
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
COMMIT="8060bc7d2856591a72545261210fa75470272110"
BASES=["https://github.com/hibi89/IL-LABS-VonNeumann/raw/",
       "https://raw.githubusercontent.com/hibi89/IL-LABS-VonNeumann/"]


def check():
    assert __debug__
    for name in ("AX-ZERO.zip","AX-ZERO.html"):
        target=(ROOT/"zero-dist"/"1.7"/name).read_bytes()
        valid=0
        for base in BASES:
            try:
                url=base+COMMIT+"/zero-dist/1.7/"+name
                with urllib.request.urlopen(url,timeout=25) as r:
                    parts=urlsplit(r.url)
                    assert parts.scheme=="https" and parts.hostname in (
                        "github.com","raw.githubusercontent.com","objects.githubusercontent.com")
                    body=r.read(len(target)+1)
                    assert r.status==200 and body==target
                    print("R001 "+json.dumps(dict(case="delivery",source=urlsplit(base).hostname,
                          os=sys.platform,name=name,status=r.status,sha=hashlib.sha256(body).hexdigest(),
                          size=len(body),type=r.headers.get_content_type())))
                    valid+=1
            except OSError as exc:
                print("R001 "+json.dumps(dict(case="delivery_error",name=name,os=sys.platform,
                      source=urlsplit(base).hostname,reason=type(exc).__name__,status=getattr(exc,"code",None))))
        assert valid>=1


if __name__=="__main__":
    check()
