"""Compare repair precision with no inference requests or example trading."""
from axz_p109 import checked,report
from discovery_edits import choose,fitness


def run():
    packets,judge = checked("properties")
    for mode in ("minimal_first","minimal_unique","extended_first","extended_unique"):
        rows = {}
        for key,t in packets:
            expr,meta = choose(t,mode.startswith("extended"),mode.endswith("unique"))
            meta["visible"] = fitness(expr,t["examples"])
            rows[key] = expr,meta
        report(mode,rows,judge)
