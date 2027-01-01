"""Opt-in AX ZERO routing for synthetic settlement.v1; no implicit model or approval."""
from .backend import apply, candidate, check_contract
from .model import ModelError
from .registry import registry, _route
from .storage import execute, RouteHold, PackageHold
from .task import digest, require


def eligible(task):
    """Only absence of any prior version permits a model fallback."""
    check_contract(task)
    if task["approved_capabilities"] != ["scratch-write"]:
        raise RouteHold("missing_write_grant")
    node = "settlement." + task["case"]["identity"]
    with registry() as db:
        body = _route(db, task)
        if body is None:
            if db.execute("SELECT 1 FROM versions WHERE node=?", (node,)).fetchone():
                raise RouteHold("no_eligible_version")
            return None
        require(body["node"] == node and body["identity"] == task["case"]["identity"]
                and body["effect"] == "pure", "experience scope")
        return body


def run(run_id, model=None):
    """Use a fresh, caller-authorized local model only on a clean experience miss."""
    if model is not None:
        require(not model.history, "fresh model session required")

    def choose(task):
        try:
            body = eligible(task)
        except (KeyError, ValueError, PackageHold) as err:
            raise RouteHold("experience_or_contract_invalid") from err
        if body is not None:
            try:
                value = apply(task["case"], body["plan"])
            except (KeyError, ValueError) as err:
                raise RouteHold("experience_plan_invalid") from err
            metrics = dict(route="L2", plan=body["plan"], node=body["node"],
                           version=body["version"], digest=digest(body), model_calls=0,
                           selection_reason="approved_experience")
        else:
            if model is None:
                raise RouteHold("model_unavailable")
            try:
                plan, value = candidate(task["case"], model)
            except (ValueError, ModelError, OSError) as err:
                raise RouteHold("model_unavailable_or_plan_rejected") from err
            metrics = dict(route="L3", plan=plan, model_calls=len(model.history),
                           usage=model.history, selection_reason="new_contract")
        metrics.update(selection="zero.settlement.v1", decision=value["status"])
        return value, metrics

    # execute checks the task, records the route, and revalidates L2 before publishing.
    return execute(run_id, choose, model)
