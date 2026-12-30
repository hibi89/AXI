"""Conservative use of new candidates to challenge the first edit, without test feedback."""
from time import monotonic
from axz_p113 import fixture,refine,search,emit,digest,fitness
from discovery_algebra import enumerate_plans,eligible


def run():
    sets = {}
    for group in ("properties","transfer"):
        sets.update(fixture(group))
    for mode in ("edits","algebra","union"):
        for q in (0,1,2):
            start = monotonic()
            rows = []
            for key,(t,inputs,answer,test) in sets.items():
                if not eligible(t):
                    continue
                edits = [e for _,e in search(t,True)[1]]
                algebra,n = enumerate_plans(t) if mode!="edits" else ([],0)
                pool = {"edits":edits,"algebra":algebra,"union":edits+algebra}[mode]
                kept,asked = refine(pool,inputs,answer,q,"split")
                hits = fitness(kept[0],test) if kept else 0
                rows.append([key,len(pool),len(asked),len(kept),hits,n,digest(kept[0]) if kept else None])
            emit(method=mode+str(q),tested=len(rows),missed=sum(x[4]<60 for x in rows),
                 false_accept=sum(x[4]<60 and x[3]>0 for x in rows),queries=sum(x[2] for x in rows),
                 held=sum(x[3]==0 for x in rows),ms=round((monotonic()-start)*1000,2),
                 columns="project,plans,queries,remaining,passed,scanned,expression_sha",rows=rows)
