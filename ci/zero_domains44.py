"""Only public problem inputs. The model sees the translated operations, never the examples."""
from random import Random
TEMPLATES={
    "catalog":"흐름: {} | 화면 12 3 | 포장 5",
    "roster":"흐름: {} | 근무 5 2 | 포장 4",
    "pantry":"흐름: {} | 보충 6 2 4 | 포장 7",
    "platform":"흐름: {} | 대기 17 | 회전 11 3",
    "calendar":"흐름: {} | 회전 19 5 | 근무 2 3",
    "carton":"흐름: {} | 포장 8 | 회전 9 4 | 포장 2",
    "booklet":"흐름: {} | 근무 4 3 | 화면 7 1 | 포장 3",
    "transfer":"흐름: {} | 화면 5 2 | 보충 1 4 5 | 대기 13",
}


def rows(name):
    seed=Random("post-43-unknown-"+name)
    # Exclude all micro-cases and sparse probes, not just their nominal ranges.
    exclude={n+d for n in (128,256,512,1000,4096,65536,100003,999983) for d in (-1,0,1)}
    usable=[i for i in range(155,1201) if i not in exclude]
    return [(37,)]+[(i,) for i in seed.sample(usable,64)]
