"""Bounded, pure settlement graph. Only validated operators can be scheduled."""
from .backend import KEYS
from .storage import ledger
from .task import canonical, digest, parse, require

TYPES = {"SELECT": ((), "key"), "FILTER": (("key",), "amounts"),
         "TOTAL": (("amounts",), "total"), "COUNT": (("amounts",), "count"),
         "JOIN": (("total", "count"), "result"),
         "REDUCE": (("amounts",), "result")}


def graph(strategy="split.v1"):
    require(strategy in ("split.v1", "compact.v2"), "unsupported procedure")
    nodes = [
        ["key", "SELECT", [], None],
        ["single", "FILTER", ["key"], "receipt"],
        ["compound", "FILTER", ["key"], "vendor_receipt"],
        ["total", "TOTAL", ["single", "compound"], None],
        ["count", "COUNT", ["single", "compound"], None],
        ["finish", "JOIN", ["total", "count"], None],
    ]
    if strategy == "compact.v2":
        return nodes[:3] + [["finish", "REDUCE", ["single", "compound"], None]]
    return nodes


def evaluate(case, plan, strategy):
    values = {}
    for name, op, parents in schedule(graph(strategy), case["identity"]):
        values[name] = operate(op, [values[p] for p in parents], case, plan)
    return values["finish"]


def schedule(nodes, identity):
    require(identity in KEYS and type(nodes) is list and 1 <= len(nodes) <= 32, "graph size")
    pending = {}
    for node in nodes:
        require(type(node) is list and len(node) == 4, "node format")
        name, op, parents, condition = node
        require(type(name) is str and name.isidentifier() and name not in pending
                and type(op) is str and op in TYPES and type(parents) is list
                and all(type(p) is str for p in parents) and len(set(parents)) == len(parents)
                and condition in (None, *KEYS), "node fields")
        pending[name] = node
    used = {p for node in nodes for p in node[2]}
    require(set(pending) - used == {"finish"} and pending["finish"][1] in ("JOIN", "REDUCE"), "graph sink")
    order = []
    seen = set()
    selected = {}
    while pending:
        ready = [n for n, (_, _, parents, _) in pending.items() if set(parents) <= seen]
        require(ready, "cycle or dangling input")
        for n in ready:
            name, op, parents, condition = pending.pop(n)
            seen.add(name)
            if condition is not None and condition != identity:
                continue
            deps = [k for k in parents if k in selected]
            inputs, output = TYPES[op]
            require(tuple(selected[k] for k in deps) == inputs, "type or join mismatch")
            selected[name] = output
            order.append((name, op, deps))
    require("finish" in selected, "missing join")
    return order


def operate(op, args, case, plan):
    if op == "SELECT":
        require(plan == {"key": KEYS[case["identity"]], "duplicate": "once", "conflict": "hold"},
                "plan mismatch")
        return plan["key"]
    if op == "FILTER":
        amounts = {}
        for row in case["rows"]:
            key = tuple(row[k] for k in args[0])
            if amounts.setdefault(key, row["cents"]) != row["cents"]:
                return None
        return list(amounts.values())
    if op == "REDUCE":
        if args[0] is None:
            return dict(status="HOLD", total_cents=None, count=None)
        return dict(status="OK", total_cents=sum(args[0]), count=len(args[0]))
    if op == "TOTAL":
        return None if args[0] is None else sum(args[0])
    if op == "COUNT":
        return None if args[0] is None else len(args[0])
    require(op == "JOIN" and (args[0] is None) == (args[1] is None), "incomplete join")
    return dict(status="HOLD" if args[0] is None else "OK", total_cents=args[0], count=args[1])


def run_graph(run, task, plan, control, lock):
    nodes = control["graph"]
    case = task["case"]
    for identity in KEYS:
        schedule(nodes, identity)
    order = schedule(nodes, case["identity"])
    signature = digest([task, plan, control, lock, "synthetic-v1", "graph.v1"])
    with ledger() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS graph_locks(
            run TEXT PRIMARY KEY REFERENCES tasks(id), signature TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS checkpoints(
            run TEXT REFERENCES graph_locks, name TEXT, value TEXT NOT NULL, hash TEXT NOT NULL,
            PRIMARY KEY(run,name))""")
        db.execute("INSERT OR IGNORE INTO graph_locks VALUES(?,?)", (run, signature))
        stored = db.execute("SELECT signature FROM graph_locks WHERE run=?", (run,)).fetchone()
        require(stored == (signature,), "checkpoint dependencies changed")
    values = {}
    trace = []
    for name, op, deps in order:
        with ledger() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT value,hash FROM checkpoints WHERE run=? AND name=?",
                             (run, name)).fetchone()
            if row:
                value = parse(row[0])
                require(digest([signature, name, value]) == row[1], "checkpoint corruption")
            else:
                value = operate(op, [values[k] for k in deps], case, plan)
                raw = canonical(value)
                require(len(raw) <= 65536, "checkpoint quota")
                db.execute("INSERT INTO checkpoints VALUES(?,?,?,?)",
                           (run, name, raw, digest([signature, name, value])))
        values[name] = value
        trace.append({"name": name, "restored": bool(row)})
    return values["finish"], trace
