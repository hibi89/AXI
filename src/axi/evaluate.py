"""Scoring side only. Never pass expected artifacts into the solver."""
from itertools import groupby

from .task import canonical


def expected(case):
    def identity(row):
        if case["identity"] == "receipt":
            return row["receipt"]
        if case["identity"] == "vendor_receipt":
            return (row["vendor"], row["receipt"])
        raise ValueError("unknown oracle policy")
    groups = groupby(sorted(case["rows"], key=identity), key=identity)
    values = [{row["cents"] for row in group} for _, group in groups]
    if any(len(v) != 1 for v in values):
        return dict(status="HOLD", count=None, total_cents=None)
    return dict(status="OK", count=len(values), total_cents=sum(sum(v) for v in values))


def grade(case, result):
    target = expected(case)
    correct = canonical(result) == canonical(target)
    return {"scorer": "settlement-exact.v1", "correct": correct,
            "critical_failure": not correct,
            "expected_hold": target["status"] == "HOLD",
            "domain_rubric": "UNASSESSED"}
