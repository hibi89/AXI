import argparse
import json
import platform
import sqlite3
import sys
from pathlib import Path

from .backend import solve_settlement
from .model import Ollama, ModelError
from .transform import CoverageHold
from .storage import execute, report, submit, RestoreHold, PackageHold, PackageInvalid, ReplacedPackage, workspace_authority
from .task import digest, parse, require


def solve(task, model=None, supplied=None, *, run_id=None):
    if task["family"] == "backend.pipeline":
        from .graph import run_pipeline
        require(model is None and supplied is None, "pipeline only accepts approved steps")
        return run_pipeline(task, run_id)
    if task["family"] == "backend.transform":
        from .transform import run
        return run(task, model, supplied)
    require(supplied is None, "only backend.transform accepts a program")
    from .domains import DOMAINS, solve_domain
    if task["family"] in DOMAINS and model is None:
        return solve_domain(task)
    if task["family"] == "backend.settlement" and not task["input_refs"]:
        return solve_settlement(task, model)
    if model is not None:
        raise NotImplementedError("model not enabled for audit")
    if task["family"] != "contract.audit" or task["input_refs"]:
        raise NotImplementedError("unsupported family or unresolved inputs")
    return ({"requirements": [r["id"] for r in task["requirements"]], "digest": digest(task)},
            {"route": "L1", "model_calls": 0, "check": "contract-only"})


def automatic(run_id, fallback=""):
    """Keep deterministic work independent of model inventory and availability."""
    from .storage import RouteHold
    from .backend import check_contract, apply, compile_plan
    def select(family):
        return Ollama(fallback, limit=1) if fallback and family == "backend.transform" else None

    def choose(task, model, connection):
        family = task["family"]
        if "scratch-write" not in task["approved_capabilities"]:
            raise RouteHold("missing_write_grant")
        if family == "backend.settlement":
            check_contract(task)
            plan = compile_plan(task["case"])
            value = apply(task["case"], plan)
            metrics = dict(route="L1", plan=plan, model_calls=0, decision=value["status"])
            reason = "settlement_rule"
        else:
            try:
                if family == "backend.transform":
                    from .transform import run
                    value, metrics = run(task, model, automatic=True, connection=connection)
                else:
                    value, metrics = solve(task, model, run_id=run_id)
            except NotImplementedError as exc:
                raise RouteHold("no_approved_expression_or_model" if family == "backend.transform"
                                else "unsupported_contract") from exc
            except ModelError as exc:
                raise RouteHold("fallback_" + str(exc)) from exc
            reason = {"PIPELINE": "approved_pipeline", "L0": "confirmed_result", "L1": "local_rule", "L2": "approved_expression",
                      "L3": "repair_candidate" if metrics.get("recovery") else "new_candidate"}[metrics["route"]]
        metrics.update(selection="auto.v1", selection_reason=reason)
        return value, metrics

    return execute(run_id, choose, select_model=select)



def chat_loop(model, *, short_context=False):
    from .model import Conversation
    chat = Conversation(model, short_context=True) if short_context else Conversation(model)
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    held = False
    try:
        if interactive:
            print("로컬 대화 · 한 줄씩 입력하세요. /clear 대화 지우기 · /exit 종료")
        while True:
            if interactive:
                print("나 > ", end="", flush=True)
            line = sys.stdin.readline(2050)
            if not line:
                break
            if len(line) == 2050 and not line.endswith("\n"):
                while line and not line.endswith("\n"):
                    line = sys.stdin.readline(2050)
                result = dict(status="HOLD", reason="question_limit")
            else:
                question = line.rstrip("\r\n")
                if question == "/exit":
                    break
                if question == "/clear":
                    chat.clear()
                    result = dict(status="CLEARED")
                else:
                    result = chat.send(question)
            held |= result["status"] == "HOLD"
            if interactive:
                if result.get("omitted"):
                    print(f"이전 문답 {result['omitted']}쌍 제외")
                print("AXI 초안 > " + result["answer"] if "answer" in result else
                      "보류 · " + result["reason"] if "reason" in result else "대화를 지웠습니다.")
            else:
                print(json.dumps(result), flush=True)
    except KeyboardInterrupt:
        return 130
    finally:
        chat.clear(close=True)
    return 3 if held else 0


def main(argv=None):
    args_in = sys.argv[1:] if argv is None else argv
    if list(args_in[:2]) == ["zero", "work"]:
        from . import zero_work
        return zero_work.main(args_in[2:])
    cli = argparse.ArgumentParser(prog="axi")
    commands = cli.add_subparsers(dest="command", required=True)
    from . import zero
    zero.configure(commands.add_parser("zero", help="offline AX ZERO solver, use zero work for natural-language records"))
    repair_view = commands.add_parser("repair-preview", help="review a built-in synthetic repair")
    repair_view.add_argument("project", choices=["A", "B"])
    repair_view.add_argument("request")
    snapshots = commands.add_parser("snapshot").add_subparsers(dest="snapshot_action", required=True)
    snapshots.add_parser("create")
    compare = snapshots.add_parser("compare")
    for side in ("left", "right"):
        compare.add_argument("--"+side, nargs=3, required=True, metavar=("FOLDER", "EVIDENCE", "AUTHORITY"))
    departure = snapshots.add_parser("departure-check")
    departure.add_argument("--evidence", required=True)
    departure.add_argument("--authority", required=True)
    for action in ("verify", "restore", "copy"):
        operation = snapshots.add_parser(action)
        operation.add_argument("folder", type=Path)
        operation.add_argument("--evidence", required=True)
        operation.add_argument("--authority", required=True)
        if action == "copy":
            operation.add_argument("--destination", type=Path, required=True)
        if action in ("restore", "copy"):
            operation.add_argument("--approve", action="store_true", required=True)
    commands.add_parser("authority").add_argument("--enroll-existing", action="store_true")
    restore = commands.add_parser("restore")
    restore.add_argument("--authority", required=True)
    restore.add_argument("--approve", action="store_true", required=True)
    diagnostic = commands.add_parser("diagnose")
    diagnostic.add_argument("--seconds", type=int, default=0)
    diagnostic.add_argument("--resume")
    commands.add_parser("export-table").add_argument("--run", required=True)
    export = commands.add_parser("export")
    export.add_argument("--run", required=True)
    export.add_argument("--redacted", action="store_true", required=True)
    export.add_argument("--include-result", action="store_true")
    inspect = commands.add_parser("inspect-export")
    inspect.add_argument("file", type=Path)
    inspect.add_argument("--spec", type=Path)
    commands.add_parser("kit-check").add_argument("--model", default="")
    commands.add_parser("local-models")
    commands.add_parser("chat-check").add_argument("--model", required=True)
    chat = commands.add_parser("chat")
    chat.add_argument("--model",required=True)
    chat.add_argument("--short-context",action="store_true")
    commands.add_parser("offline-check").add_argument("--model", default="")
    ask = commands.add_parser("ask")
    ask.add_argument("--question")
    ask.add_argument("--recheck", metavar="INPUT_RECEIPT")
    ask.add_argument("--text", type=Path, action="append", default=[])
    ask.add_argument("--model", default="")
    ask.add_argument("--total-by", metavar="ID_COLUMN")
    ask.add_argument("--unit-column", metavar="UNIT_COLUMN")
    doctor = commands.add_parser("doctor")
    doctor.add_argument("--model")
    doctor.add_argument("--gpu", action="store_true")
    commands.add_parser("ui").add_argument("--restore-snapshot", action="store_true")
    commands.add_parser("audit")
    task = commands.add_parser("task")
    task.add_argument("action", choices=["submit"])
    task.add_argument("--spec", required=True, type=Path)
    task.add_argument("--asset", nargs=2, metavar=("ID", "VERSION"))
    run = commands.add_parser("run")
    run.add_argument("run_id")
    method = run.add_mutually_exclusive_group()
    method.add_argument("--resume-pipeline", action="store_true")
    method.add_argument("--auto", nargs="?", const="", metavar="FALLBACK_MODEL",
                        help="prefer local rules or approved transforms, optionally allow one model call")
    method.add_argument("--program", type=Path)
    method.add_argument("--model", help="explicit local Ollama model, synthetic data only")
    ctl = commands.add_parser("control")
    ctl.add_argument("action", choices=["pause", "resume", "cancel"])
    ctl.add_argument("run_id")
    scan = commands.add_parser("scan-held")
    scan.add_argument("--limit", type=int, default=10)
    scan.add_argument("--before", type=int)
    retry = commands.add_parser("retry-held")
    retry.add_argument("run_id")
    retry.add_argument("--approve", metavar="EVIDENCE")
    activity_parser = commands.add_parser("activity")
    activity_parser.add_argument("--limit", type=int, default=50)
    activity_parser.add_argument("--before", type=int)
    activity_parser.add_argument("--snapshot", type=int)
    queue = commands.add_parser("queue")
    queue.add_argument("--limit", type=int, default=50)
    queue.add_argument("--before", type=int)
    queue.add_argument("--snapshot", type=int)
    compare = commands.add_parser("compare-research")
    compare.add_argument("--before", required=True)
    compare.add_argument("--after", required=True)
    commands.add_parser("review-research").add_argument("--run", required=True)
    commands.add_parser("report").add_argument("--run", dest="run_id", required=True)
    review = commands.add_parser("review-python")
    review.add_argument("file", type=Path)
    review.add_argument("--flow", action="store_true", help="also inspect immediate control transfers")
    review.add_argument("--synthetic", action="store_true", required=True)
    follow = commands.add_parser("append-workflow")
    follow.add_argument("run_id")
    follow.add_argument("file", type=Path)
    prepare = commands.add_parser("prepare-pipeline")
    prepare.add_argument("file", type=Path)
    prepare.add_argument("--refresh", action="store_true")
    inspect_run = commands.add_parser("inspect-benchmark")
    inspect_run.add_argument("run_id")
    inspect_run.add_argument("--evidence", required=True)
    inspect_run.add_argument("--corpus", type=Path, default=Path("benchmarks/backend40"))
    bench = commands.add_parser("bench")
    bench.add_argument("action", choices=["run", "compare"])
    bench.add_argument("--suite", choices=["backend", "backend40"], required=True)
    bench.add_argument("--arm", choices=["base", "B0", "B1", "B2", "B3", "B4", "B5"])
    bench.add_argument("--mode", choices=["model", "deterministic", "replay"], default="model")
    bench.add_argument("--model")
    bench.add_argument("--corpus", type=Path, default=Path("benchmarks/backend40"))
    bench.add_argument("--source", default="UNVERIFIED")
    exp = commands.add_parser("experience").add_subparsers(dest="op", required=True)
    induce_cmd = exp.add_parser("induce")
    induce_cmd.add_argument("--spec", type=Path, required=True)
    induce_cmd.add_argument("--examples", type=Path, required=True)
    induce_cmd.add_argument("--approve", metavar="EVIDENCE")
    induce_cmd.add_argument("--infer-ceiling", action="store_true",
                            help="test a cap observed in examples, with a second overflow witness")
    induce_cmd.add_argument("--band", nargs=3, type=int, metavar=("LOW", "HIGH", "AMOUNT"),
                            help="deduct AMOUNT inside the inclusive list sum range")
    induce_cmd.add_argument("--ceiling", type=int, help="known upper limit for sum-based results")
    retest = exp.add_parser("revalidate")
    retest.add_argument("node")
    retest.add_argument("version", type=int)
    retest.add_argument("--original", type=Path, required=True)
    retest.add_argument("--checks", type=Path, required=True)
    preview = exp.add_parser("preview")
    preview.add_argument("--spec", type=Path, required=True)
    preview.add_argument("--select")
    preview.add_argument("files", type=Path, nargs="+")
    assessment = exp.add_parser("assess")
    assessment.add_argument("node")
    assessment.add_argument("version",type=int)
    assessment.add_argument("--spec", type=Path, required=True)
    assessment.add_argument("--sha256", required=True)
    pin_cmd = exp.add_parser("pin-rejected")
    pin_cmd.add_argument("node")
    pin_cmd.add_argument("version", type=int)
    pin_cmd.add_argument("--sha256", required=True)
    pin_cmd.add_argument("--approve", metavar="EVIDENCE")
    repair_cmd = exp.add_parser("repair")
    repair_cmd.add_argument("node")
    repair_cmd.add_argument("version", type=int)
    repair_cmd.add_argument("--original", type=Path, required=True)
    repair_cmd.add_argument("--correction", nargs=2, action="append", default=[], metavar=("RUN", "ANSWER"))
    repair_cmd.add_argument("--failed-checks", type=Path)
    repair_cmd.add_argument("--approve", metavar="EVIDENCE")
    for action in ("export-notice", "review-notice"):
        notice_cmd = exp.add_parser(action)
        notice_cmd.add_argument("node")
        notice_cmd.add_argument("version", type=int)
        if action == "review-notice":
            for option in ("notice", "original", "checks"):
                notice_cmd.add_argument("--"+option, type=Path, required=True)
            notice_cmd.add_argument("--approve", metavar="EVIDENCE")
    dispute = exp.add_parser("counterexample")
    dispute.add_argument("run_id")
    dispute.add_argument("--expected", type=Path, required=True)
    dispute.add_argument("--approve", metavar="EVIDENCE")
    confirm = exp.add_parser("confirm-result")
    confirm.add_argument("run_id")
    confirm.add_argument("--expected", type=Path, required=True)
    confirm.add_argument("--through", required=True)
    exp.add_parser("withdraw-result").add_argument("run_id")
    extract = exp.add_parser("extract")
    extract.add_argument("run_id")
    extract.add_argument("--strategy", choices=["split.v1", "compact.v2"], default="split.v1")
    impact = exp.add_parser("impact")
    impact.add_argument("node")
    impact.add_argument("version", type=int)
    impact.add_argument("--after", type=int, default=0)
    impact.add_argument("--limit", type=int, default=50)
    info = exp.add_parser("details")
    info.add_argument("node")
    info.add_argument("version", type=int)
    exp.add_parser("discover").add_argument("term")
    exp.add_parser("search").add_argument("term", nargs="?", default="")
    for action in ("verify", "promote", "rollback", "revoke"):
        sub = exp.add_parser(action)
        sub.add_argument("node")
        sub.add_argument("version", type=int)
        if action == "verify":
            sub.add_argument("--checks", type=Path)
            sub.add_argument("--correction", nargs=2, action="append", default=[], metavar=("RUN", "ANSWER"))
        else:
            sub.add_argument("--reason", required=True)
    node = commands.add_parser("node").add_subparsers(dest="op", required=True)
    node.add_parser("export").add_argument("name")
    for action in ("inspect", "validate", "preflight", "run"):
        sub = node.add_parser(action)
        sub.add_argument("file", type=Path)
        if action == "run":
            sub.add_argument("run_id")
            sub.add_argument("--resume", action="store_true")
            sub.add_argument("--expect-preview", help="require the selected preview binding")
    assets = commands.add_parser("asset").add_subparsers(dest="op", required=True)
    assets.add_parser("list")
    add = assets.add_parser("register")
    add.add_argument("file", type=Path)
    revoke = assets.add_parser("revoke")
    revoke.add_argument("name")
    revoke.add_argument("version", type=int)
    args = cli.parse_args(argv)
    try:
        if args.command == "zero":
            return zero.run(args)
        if args.command == "repair-preview":
            from .repair import draft
            result = draft(args.project, args.request)
            print(json.dumps(result, sort_keys=True))
            return 3 if result["decision"] in ("CHOOSE", "HOLD") else 0
        if args.command == "kit-check":
            from .model import kit_check
            try:
                result = kit_check(args.model)
            except KeyboardInterrupt:
                return 130
            print(json.dumps(result))
            return 3 if result["status"] == "HOLD" else 0
        if args.command == "local-models":
            from .model import list_local_models
            result = list_local_models()
            print(json.dumps(result))
            return 0 if result["candidates"] else 3
        if args.command == "chat-check":
            from .model import conversation_check
            try:
                result = conversation_check(args.model)
            except KeyboardInterrupt:
                return 130
            print(json.dumps(result))
            return 0 if result["status"] == "PROBES_PASS" else 3
        if args.command == "chat":
            return chat_loop(args.model, short_context=args.short_context)
        if args.command == "offline-check":
            from .model import offline_check
            result = offline_check(args.model)
            print(json.dumps(result))
            return 3 if result["status"] == "HOLD" else 0
        if args.command == "ask":
            from .model import offline_ask
            question = args.question if args.question is not None else sys.stdin.readline(2049)
            result = offline_ask(question.rstrip("\r\n"), args.text, args.model, recheck=args.recheck,
                                 total_by=args.total_by, unit_column=args.unit_column)
            print(json.dumps(result, ensure_ascii=not sys.stdout.isatty()))
            return 3 if result["status"] == "HOLD" else 0
        if args.command == "snapshot":
            from .storage import snapshot_create, snapshot_check, departure_check, snapshot_copy
            try:
                if args.snapshot_action == "create":
                    result = snapshot_create()
                elif args.snapshot_action == "compare":
                    from .storage import snapshot_compare
                    result = snapshot_compare(args.left, args.right)
                elif args.snapshot_action == "copy":
                    result = snapshot_copy(args.folder, args.destination, args.evidence, args.authority)
                elif args.snapshot_action == "departure-check":
                    result = departure_check(args.evidence, args.authority)
                else:
                    result = snapshot_check(args.folder, args.evidence, args.authority,
                                            restore=args.snapshot_action == "restore")
            except (ValueError, OSError, sqlite3.Error, RecursionError, KeyError, TypeError) as exc:
                print(json.dumps(dict(status="HOLD", reason=str(exc) if isinstance(exc, RestoreHold)
                                      else "snapshot_check_failed")))
                return 3
            print(json.dumps(result))
            return 3 if result["status"] == "HOLD" else 0
        if args.command in ("authority", "restore"):
            result = (workspace_authority(enroll=args.enroll_existing) if args.command == "authority"
                      else workspace_authority(expected=args.authority))
            print(json.dumps(result))
            return 0
        if args.command == "scan-held":
            from .storage import scan_held
            result = scan_held(args.limit, args.before)
            print(json.dumps(result))
            return 0 if result["status"] == "OK" else 3
        if args.command == "retry-held":
            from .storage import retry_held
            result = retry_held(args.run_id, approve=args.approve)
            print(json.dumps(result))
            return 3 if result["status"] == "HOLD" else 0
        if args.command == "activity":
            from .audit import activity
            result = activity(args.limit, before=args.before, snapshot=args.snapshot)
            print(json.dumps(result))
            return 0 if result["status"] == "OK" else 3
        if args.command == "queue":
            from .storage import ledger, queue_page
            with ledger() as db:
                print(json.dumps(queue_page(db, args.before, args.snapshot, args.limit)))
            return 0
        if args.command == "review-python":
            from .domains import submit_review
            print(json.dumps(dict(run_id=submit_review(args.file,flow=args.flow), status="QUEUED")))
            return 0
        if args.command == "append-workflow":
            from .node import bounded
            from .storage import append_workflow
            outcome = append_workflow(args.run_id, parse(bounded(args.file, 65536)))
            print(json.dumps(outcome))
            return 3 if outcome["status"] == "CONFLICT" else 0
        if args.command == "prepare-pipeline":
            from .graph import prepare_pipeline
            print(json.dumps(prepare_pipeline(args.file, args.refresh)))
            return 0
        if args.command == "inspect-benchmark":
            from .backend40 import inspect_benchmark
            try:
                result = inspect_benchmark(args.corpus, args.run_id, args.evidence)
            except (OSError, ValueError, LookupError, AttributeError, TypeError, RecursionError, ArithmeticError):
                print(json.dumps(dict(status="HOLD", reason="benchmark_evidence_unconfirmed")))
                return 3
            print(json.dumps(result))
            return 0
        if args.command == "diagnose":
            from .diagnostic import diagnose
            result = diagnose(args.seconds, args.resume)
            print(json.dumps(result))
            return 0 if result["status"] == "FINISHED" else 3
        if args.command == "export-table":
            from .transfer import export_table
            print(json.dumps(export_table(args.run)))
            return 0
        if args.command == "export":
            from .transfer import export_run
            print(json.dumps(export_run(args.run, args.include_result)))
            return 0
        if args.command == "compare-research":
            from .domains import compare_research
            result = compare_research(args.before, args.after)
            print(json.dumps(result, ensure_ascii=not sys.stdout.isatty()))
            return 3 if result["after"]["state"] == "HOLD" else 0
        if args.command == "review-research":
            from .domains import research_review
            result = research_review(args.run)
            print(json.dumps(result, ensure_ascii=not sys.stdout.isatty()))
            return 3 if result["state"] == "HOLD" else 0
        if args.command == "inspect-export":
            from .transfer import inspect_export
            from .node import bounded
            spec = parse(bounded(args.spec, 65536)) if args.spec else None
            result = inspect_export(args.file, spec)
            print(json.dumps(result))
            return 3 if result["issues"] else 0
        if args.command == "control":
            from .storage import control
            print(json.dumps(control(args.run_id, args.action)))
            return 0
        if args.command == "audit":
            from .audit import inspect_store
            result = inspect_store()
            print(json.dumps(result))
            return 0 if result["status"] == "CLEAN" else 3
        if args.command == "ui":
            from .ui import start
            return start(restore=args.restore_snapshot)
        if args.command == "doctor":
            from .diagnostic import resource_snapshot
            with sqlite3.connect(":memory:") as db:
                db.execute("SELECT 1")
            db.close()
            result = dict(python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                          system={"win32": "Windows", "linux": "Linux", "darwin": "Darwin"}.get(sys.platform, sys.platform),
                          offline=True, model="NOT_RUN", resources=resource_snapshot())
            if args.gpu:
                from .diagnostic import gpu_observation, gpu_resources
                result["gpu"] = gpu_observation()
                result["resources"] = gpu_resources(result["resources"],result["gpu"])
            if args.model:
                from .model import local_model
                try:
                    info = result["inventory"] = local_model(args.model)
                    result["model_pin"] = info["name"] + "@sha256:" + info["digest"]
                except ModelError as exc:
                    result["hold"] = str(exc)
                    print(json.dumps(result))
                    return 3
        elif args.command == "bench":
            if args.suite == "backend40":
                from .backend40 import run as run40
                require((args.action == "run") == bool(args.arm), "select one arm or compare")
                result = run40(args.corpus, args.mode, args.model, "B0" if args.arm == "base" else (args.arm or "compare"),
                               args.source)
                print(json.dumps(result))
                return 1 if result["counts"]["FAILED"] else 3 if result["counts"]["NOT_RUN"] else 0
            require(args.mode != "replay", "replay requires backend40")
            require(args.action != "compare" or args.arm is None, "compare always runs all arms")
            if args.action == "compare" or args.arm in ("B2", "B3", "B4", "B5"):
                from .paired import compare
                result = compare(args.mode, args.model, args.source, repetitions=1 if args.arm else 3,
                                 selected=args.arm)
                if args.arm and "results" in result:
                    result["selected"] = result["results"]["B0" if args.arm == "base" else args.arm]
                print(json.dumps(result))
                if result["status"] == "NOT_RUN":
                    return 3
                return int(any(r["passed"] != r["n"] for r in result["results"].values()))
            require(args.arm, "select arm")
            from .bench import bench
            result = bench("B0" if args.arm == "base" else args.arm, args.mode, args.model, args.source)
            print(json.dumps(result))
            return 1 if result["counts"]["FAILED"] else 3 if result["counts"]["NOT_RUN"] else 0
        elif args.command == "asset":
            from .assets import catalog, register, withdraw
            from .node import bounded
            if args.op == "register":
                result = register(parse(bounded(args.file, 65536)))
            elif args.op == "list":
                result = catalog()
            else:
                result = withdraw(args.name, args.version)
        elif args.command == "experience":
            from . import registry
            if args.op == "induce":
                from .transform import induce
                from .node import bounded
                result = induce(parse(bounded(args.spec, 65536)), parse(bounded(args.examples, 65536)),
                                approve=args.approve, ceiling=args.ceiling, band=args.band, infer_ceiling=args.infer_ceiling)
                print(json.dumps(result))
                return 3 if result["status"] == "HOLD" else 0
            if args.op == "preview":
                from .node import bounded
                from .preview import plan
                result = plan(parse(bounded(args.spec, 65536)), args.files, args.select)
                print(json.dumps(result, sort_keys=True))
                return {"READY": 0, "FAILED": 2}.get(result["decision"], 3)
            if args.op == "assess":
                from .node import bounded
                result = registry.assess(args.node,args.version,args.sha256,parse(bounded(args.spec,65536)))
                print(json.dumps(result))
                return 0 if result["status"]=="COMPATIBLE" else 3
            if args.op == "pin-rejected":
                from .transform import pin_rejected
                print(json.dumps(pin_rejected(args.node, args.version, args.sha256, approve=args.approve)))
                return 0
            if args.op == "repair":
                from .transform import repair
                from .node import bounded
                require(len(args.correction) <= 45, "correction limit")
                corrections = [(run, parse(bounded(Path(path), 65536))) for run, path in args.correction]
                result = repair(args.node, args.version, parse(bounded(args.original, 65536)),
                                corrections, failed_checks=parse(bounded(args.failed_checks, 65536))
                                if args.failed_checks else None, approve=args.approve)
                print(json.dumps(result))
                return 3 if result["status"] == "HOLD" else 0
            if args.op in ("export-notice", "review-notice"):
                from .transform import export_notice, apply_notice
                from .node import bounded
                if args.op == "export-notice":
                    result = export_notice(args.node, args.version)
                else:
                    result = apply_notice(args.node, args.version, parse(bounded(args.notice, 4096)),
                                          parse(bounded(args.original, 65536)), parse(bounded(args.checks, 65536)),
                                          approve=args.approve)
                print(json.dumps(result))
                return 0 if result["status"] in ("EXPORTED","QUARANTINED") else 3
            if args.op == "counterexample":
                from .transform import counterexample
                from .node import bounded
                result = counterexample(args.run_id, parse(bounded(args.expected, 65536)), approve=args.approve)
                print(json.dumps(result))
                return 0 if result["status"] in ("MATCH", "QUARANTINED") else 3
            if args.op in ("confirm-result", "withdraw-result"):
                from .node import bounded
                from .transform import review_result
                result = (review_result(args.run_id, withdraw=True) if args.op == "withdraw-result" else
                          review_result(args.run_id, parse(bounded(args.expected, 1048576)), args.through))
            elif args.op == "extract":
                result = registry.extract(args.run_id, args.strategy)
            elif args.op == "impact":
                from .audit import impact
                result = impact(args.node, args.version, args.after, args.limit)
                print(json.dumps(result))
                return 3 if result["status"] in ("HOLD", "REVIEW") else 0
            elif args.op == "details":
                result = registry.details(args.node, args.version)
            elif args.op == "discover":
                result = registry.discover(args.term)
            elif args.op == "search":
                result = registry.search(args.term)
            elif args.op == "revalidate":
                from .node import bounded
                from .transform import revalidate
                result = revalidate(args.node, args.version, parse(bounded(args.original, 65536)),
                                    parse(bounded(args.checks, 65536)))
                print(json.dumps(result))
                return 0 if result["state"] == "promoted" else 3
            elif args.op == "verify":
                from .node import bounded
                probes = parse(bounded(args.checks, 65536)) if args.checks else None
                require(len(args.correction) <= 512, "too many corrections")
                corrections = [(run, parse(bounded(Path(path), 65536))) for run, path in args.correction]
                result = registry.verify(args.node, args.version, probes, corrections=corrections)
            else:
                result = registry.change(args.node, args.version, args.op, args.reason)
        elif args.command == "node":
            from .node import operate
            result = operate(args)
            if args.op == "preflight":
                print(json.dumps(result))
                return 0 if result["status"] == "MATCH" else 3
        elif args.command == "task":
            with args.spec.open("rb") as source:
                raw = source.read(65537)
            require(len(raw) <= 65536, "oversize spec")
            spec = parse(raw)
            if args.asset:
                from .assets import catalog, reference
                from .task import validate
                validate(spec)
                require(spec["family"] == "backend.settlement" and not spec["input_refs"],
                        "asset requires an unbound settlement contract")
                name, version = args.asset
                chosen = [item for item in catalog() if item["asset_id"] == name
                          and str(item["version"]) == version and item["revoked_at"] is None]
                require(len(chosen) == 1, "unknown or withdrawn asset")
                spec["input_refs"] = [reference(chosen[0], spec["case"]["identity"])]
            result = {"run_id": submit(spec)}
        elif args.command == "run":
            if args.resume_pipeline:
                from .graph import resume_pipeline
                result = resume_pipeline(args.run_id)
                print(json.dumps(result))
                return 0 if result["events"][-1]["state"] == "COMPLETED" else 3
            if args.auto is not None:
                result = automatic(args.run_id, args.auto)
                print(json.dumps(result))
                return 3 if result["events"][-1]["state"] == "HOLD" else 0
            model = Ollama(args.model) if args.model else None
            from .node import bounded
            supplied = parse(bounded(args.program, 8192)) if args.program else None
            require(not args.program or type(supplied) is dict, "program object")
            result = execute(args.run_id, lambda task: solve(task, model, supplied, run_id=args.run_id), model)
        else:
            result = report(args.run_id)
        print(json.dumps(result))
        return 0
    except CoverageHold as exc:
        print(json.dumps(dict(status="HOLD", reason="untested_conditional_arms",
                              missing=exc.missing, total=exc.total)))
        return 3
    except PackageInvalid as exc:
        print(json.dumps(dict(status="FAILED", reason=str(exc))), file=sys.stderr)
        return 2
    except (RestoreHold, PackageHold, ReplacedPackage) as exc:
        print(json.dumps(dict(status="HOLD", reason=str(exc))))
        return 3
    except (SyntaxError, ModelError, OSError, ValueError, sqlite3.Error, NotImplementedError, RecursionError) as exc:
        print(json.dumps({"error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
