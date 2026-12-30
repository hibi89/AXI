"""Review-only plan. All grants are external to the request and synthetic files."""
from axi.task import digest,require
from axi.repair import draft,PROJECTS,checksum,edit_expression
from mission_scope import layout,snapshot
from mission_seed import files

OPTIONS = ("read","propose","verify","apply","restore")


def policy(project,revision,grants):
    require(project in PROJECTS and type(revision) is int and revision>0,"context")
    require(type(grants) in (list,tuple) and all(k in OPTIONS for k in grants)
            and len(set(grants))==len(grants),"grants")
    return dict(project=project,revision=revision,grants=sorted(grants))


def edited(project):
    name,source,symbol,receipt,vendor = PROJECTS[project]
    out = {name:edit_expression(source,symbol,receipt,vendor)}
    if project=="A":
        out["policy.txt"] = "vendor_receipt\n"
    return out


def inspect(root,context,request,*,identity=None,unit=None,conflict=None):
    ctx = policy(**context)
    project = ctx["project"]
    base = dict(context=ctx,request=request,execution="NOT_RUN",effects=[],model_calls=0)
    def stop(reason):
        return dict(base,decision="HOLD",reason=reason)
    if "read" not in ctx["grants"]:
        return stop("read_required")
    if type(request) is not str or not 0<len(request)<=512:
        return stop("request")
    snapshot_data = snapshot(root,project,layout(project))
    supplied = snapshot_data["files"]
    if supplied!=files(project):
        return stop("outside_reviewed_fixture")
    plan = draft(project,request)
    base.update(selection=sorted(supplied),source=digest(snapshot_data),
                comparison=plan["comparison"],identity=plan["identity"])
    if plan["decision"]=="CHOOSE":
        return dict(base,decision="CHOOSE",question=plan["question"])
    if plan["decision"]=="HOLD":
        return stop(plan["reason"])
    if (identity,unit,conflict)!=(plan["identity"],"cents","hold"):
        return stop("confirm_requirements")
    requirements = dict(R1=dict(goal="deduplicate",file=PROJECTS[project][0],identity=identity),
                        R2=dict(amount=unit,conflict=conflict),R3=dict(output="review_patch"))
    base.update(requirements=requirements)
    if plan["decision"]=="NO_CHANGE":
        return dict(base,decision="NO_CHANGE")
    if "propose" not in ctx["grants"]:
        return stop("proposal_required")
    updates = edited(project)
    require(len(plan["changes"])==len(updates) and
            {x["file"] for x in plan["changes"]}==set(updates),"duplicate change")
    changes = []
    for row in plan["changes"]:
        name = row["file"]
        require(row["before"]==checksum(supplied[name]) and row["after"]==checksum(updates[name]),
                "content mismatch")
        old,new = supplied[name].splitlines(True),updates[name].splitlines(True)
        diff = [i for i,(a,b) in enumerate(zip(old,new),1) if a!=b]
        require(len(old)==len(new) and len(diff)==1,"unexpected extent")
        changes.append(dict(row,lines=diff,requirements=list(requirements)))
    base.update(decision="DRAFT",changes=changes)
    return dict(base,review=digest(base))


def changed(before,after):
    return sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
