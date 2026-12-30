"""Read-only settlement candidate preview. A decision never authorizes a write."""
from . import node, registry
from .backend import check_contract, KEYS
from .task import digest, require, validate

DAMAGED = {"invalid_envelope", "invalid_metadata", "missing_metadata",
           "envelope_mismatch", "package_mismatch"}


def plan(task, files, select=None):
    """Compare explicit local files for a fresh task; no automatic route changes."""
    require(0 < len(files) <= 16, "candidate count")
    require(type(task) is dict and task.get("family") == "backend.settlement"
            and type(task.get("case")) is dict, "settlement only")
    case = task["case"]
    missing = "identity" not in case
    # Validate the other fields even if clarification is needed. This temporary
    # value never reaches assessment, selection, task digest or execution.
    spec = dict(task, case=dict(case, identity="receipt")) if missing else task
    check_contract(validate(spec))
    require(not task["input_refs"], "inline settlement only")
    rows = []
    out = dict(schema="axi.preview.v1", task_digest=digest(task), requested_mode="file",
               requirement_ids=[r["id"] for r in task["requirements"]],
               candidates=rows, selected=None, allowed_effects=[], execution="NOT_RUN",
               remaining_budget=task["constraints"]["budget"], model_calls=0)

    def stop(decision, reason):
        return dict(out, decision=decision, reason=reason)

    for index, path in enumerate(files):
        info = node.preflight(path, include_binding=True)
        identity = info.get("identity")
        aliases = [path.stem]
        if info.get("family") == "backend.settlement":
            aliases += ["정산", "settlement"]
        row = dict(index=index, alias=path.stem, aliases=aliases, node=info.get("node"),
                   identity=identity, fields=KEYS.get(identity, []),
                   version=info.get("version"), activation=info.get("activation"),
                   body_digest=info.get("body_digest"), file_digest=info.get("envelope_sha256"),
                   eligible=False, reason=info.get("reason"))
        rows.append(row)
        if info["status"] != "MATCH":
            continue
        if info["family"] != task["family"]:
            row["reason"] = "family_changed"
        elif missing:
            row["reason"] = "identity_required"
        elif case["identity"] != identity:
            row["reason"] = "settlement_identity_mismatch"
        else:
            checked = registry.assess(row["node"], row["version"], row["body_digest"], task)
            if checked["status"] != "COMPATIBLE":
                row["reason"] = checked["reason"]
            elif checked["activation"] != row["activation"]:
                row["reason"] = "activation_changed"
            else:
                row.update(eligible=True, reason="compatible", environment=checked["environment"])

    matches = rows
    if select is not None:
        exact = [r for r in rows if r["node"] == select]
        matches = exact or [r for r in rows if select in r["aliases"]]
    for row in rows:
        if row["reason"] in DAMAGED:
            return stop("FAILED", row["reason"])
    if not matches:
        return stop("HOLD", "selection_not_found")
    if not task["approved_capabilities"]:
        return stop("HOLD", "write_grant_missing")
    if missing and any(r["reason"] == "identity_required" for r in matches):
        return stop("CHOOSE", "identity_required")
    ready = [r for r in matches if r["eligible"]]
    if not ready:
        return stop("HOLD", matches[0]["reason"] if len(matches) == 1 else "no_compatible_candidate")
    if len(ready) != 1:
        return stop("CHOOSE", "ambiguous_selection")
    chosen = ready[0]
    binding = node.preview_binding(task, chosen["node"], chosen["version"],
                                   chosen["body_digest"], chosen["activation"])
    return dict(out, decision="READY", selected=dict(chosen, route="AXNODE", binding=binding),
                allowed_effects=[task["output_schema"]["path"]])
