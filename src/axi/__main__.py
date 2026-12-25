import argparse
import json
import platform
import sqlite3
import sys
from pathlib import Path

from .storage import execute, report, submit
from .task import digest, parse, require


def solve(task):
    if task["family"] != "contract.audit" or task["input_refs"]:
        raise NotImplementedError("unsupported family or unresolved inputs")
    return ({"requirements": [r["id"] for r in task["requirements"]], "digest": digest(task)},
            {"route": "L1", "model_calls": 0, "check": "contract-only"})


def main(argv=None):
    cli = argparse.ArgumentParser(prog="axi")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    task = commands.add_parser("task")
    task.add_argument("action", choices=["submit"])
    task.add_argument("--spec", required=True, type=Path)
    commands.add_parser("run").add_argument("run_id")
    commands.add_parser("report").add_argument("--run", dest="run_id", required=True)
    args = cli.parse_args(argv)
    try:
        if args.command == "doctor":
            with sqlite3.connect(":memory:") as db:
                db.execute("SELECT 1")
            db.close()
            result = dict(python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                          system=platform.system(), offline=True, model="NOT_RUN")
        elif args.command == "task":
            with args.spec.open("rb") as source:
                raw = source.read(65537)
            require(len(raw) <= 65536, "oversize spec")
            result = {"run_id": submit(parse(raw))}
        elif args.command == "run":
            result = execute(args.run_id, solve)
        else:
            result = report(args.run_id)
        print(json.dumps(result))
        return 0
    except (OSError, ValueError, sqlite3.Error, NotImplementedError, RecursionError) as exc:
        print(json.dumps({"error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
