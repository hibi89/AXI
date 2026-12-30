"""Infer a *candidate* settlement identity from observed behavior, without grants."""
from .backend import apply, compile_plan, KEYS
from .task import digest, require, fields


def infer_identity(observations):
    """Closed two-policy family. Outcomes constrain candidates, never approve them."""
    require(type(observations) is list and 1 <= len(observations) <= 32, "probe count")
    viable = set(KEYS)
    witnesses = {}
    for index, probe in enumerate(observations):
        fields(probe, "rows observed")
        observed = probe["observed"]
        fields(observed, "status total_cents count")
        for identity in KEYS:
            case = dict(identity=identity, conflict="hold", rows=probe["rows"])
            candidate = apply(case, compile_plan(case))
            if digest(candidate) != digest(observed):
                viable.discard(identity)
                witnesses.setdefault(identity, index)
    result = dict(probes=len(observations), evidence=digest(observations),
                  excluded_by=witnesses, candidates=sorted(viable))
    if len(viable) != 1:
        return dict(result, status="CHOOSE" if viable else "HOLD")
    return dict(result, status="DRAFT", identity=next(iter(viable)))


def adapt_json(rows, mapping):
    """B maps reviewed JSON fields to the fixed inline settlement input schema."""
    fields(mapping, "vendor receipt cents")
    require(all(type(v) is str and v for v in mapping.values())
            and len(set(mapping.values())) == 3, "ambiguous fields")
    require(type(rows) is list and len(rows) <= 500, "rows")
    out = []
    for row in rows:
        require(type(row) is dict and set(row) == set(mapping.values()), "schema changed")
        out.append({k: row[v] for k, v in mapping.items()})
    from .backend import validate_case
    return validate_case(dict(identity="receipt", conflict="hold", rows=out))["rows"]
