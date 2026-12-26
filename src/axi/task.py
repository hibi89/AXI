"""Fail closed on ambiguous contracts. Only the operator supplies capabilities."""
import hashlib
import json
import re
from pathlib import PurePosixPath, PureWindowsPath


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse(raw):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError("duplicate field")
        return dict(items)
    result = json.loads(raw, object_pairs_hook=unique)
    canonical(result)
    return result


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def relative(name):
    require(isinstance(name, str) and 0 < len(name) <= 200, "path length")
    for part in name.split("/"):
        require(re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part)
                and not part.endswith(".") and not PureWindowsPath(part).is_reserved(),
                "unsafe path")
    return PurePosixPath(name)


def fields(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys.split()), "contract fields")


def label(s):
    require(isinstance(s, str) and s.strip() and s.strip().upper() != "UNKNOWN",
            "missing or unknown value")


def validate(t):
    require(type(t) is dict, "task")
    from .domains import DOMAINS
    extra = " case" if t.get("family") in (*DOMAINS, "backend.settlement", "backend.transform", "backend.pipeline") else ""
    fields(t, "task_id family objective requirements input_refs constraints "
           "output_schema environment_fingerprint risk_class evaluator_version approved_capabilities" + extra)
    for k in ("task_id", "family", "objective", "environment_fingerprint", "evaluator_version"):
        label(t[k])
    require(t["risk_class"] == "synthetic", "only synthetic tasks enabled")
    require(t["approved_capabilities"] in ([], ["scratch-write"]), "capability denied")
    c = t["constraints"]
    fields(c, "offline budget allowed_paths")
    require(c["offline"] is True and type(c["budget"]) is int and 0 < c["budget"] <= 10000,
            "offline or budget")
    for items in (t["requirements"], c["allowed_paths"]):
        require(type(items) is list and items, "empty list")
    ids = set()
    for r in t["requirements"]:
        fields(r, "id text weight critical acceptance_ref")
        for k in ("id", "text", "acceptance_ref"):
            label(r[k])
        require(type(r["critical"]) is bool and type(r["weight"]) is int
                and 0 < r["weight"] <= 100 and r["id"] not in ids, "invalid requirement")
        ids.add(r["id"])
    require(sum(r["weight"] for r in t["requirements"]) == 100, "weights")
    require(type(t["input_refs"]) is list, "input list")
    seen = set()
    for ref in t["input_refs"]:
        fields(ref, "path sha256 sensitivity")
        relative(ref["path"])
        require(ref["path"].casefold() not in seen and ref["sensitivity"] == "synthetic"
                and isinstance(ref["sha256"], str) and re.fullmatch("[0-9a-f]{64}", ref["sha256"]),
                "input reference")
        seen.add(ref["path"].casefold())
    fields(t["output_schema"], "path type")
    require(t["output_schema"]["type"] == "object", "output type")
    for path in c["allowed_paths"]:
        relative(path)
    require(str(relative(t["output_schema"]["path"])) in c["allowed_paths"], "output scope")
    if extra:
        require(type(t["case"]) is dict, "case")
    if t["family"] == "backend.pipeline":
        from .graph import pipeline_order
        pipeline_order(t)
    if t["family"] == "backend.transform":
        from .transform import contract
        contract(t)
    if t["family"] == "backend.settlement":
        from .backend import validate_case
        validate_case(t["case"])
        if t["input_refs"]:
            from .assets import bindings
            bindings(t)
    return t
