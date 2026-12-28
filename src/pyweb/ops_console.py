"""Opt-in operational reports for PyWeb Console.

Register with console.register(ReportCommand(db, "ops:jobs", Job.query, report)).
Use a trusted scoped query factory for tenant-specific reports. The reporter
takes (query, now=<Unix seconds>) and returns named counts including total.
Example arguments: --only overdue --max-count overdue=2 --json
"""
import argparse
import json
import re
import time

from .console import Command
from .orm_tools import sync_call


def _budget(text):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}=[0-9]{1,18}", text):
        raise argparse.ArgumentTypeError("Expected metric=nonnegative_integer")
    name, limit = text.split("=")
    return name, int(limit)


class ReportCommand(Command):
    description = "Inspect scoped counts and enforce optional operational budgets."

    def __init__(self, db, name, scope, report, *, clock=time.time):
        if not all(callable(fn) for fn in (scope, report, clock)):
            raise TypeError("Expected scope, report and clock callables")
        self.db, self.name = db, name
        self.scope, self.report, self.clock = scope, report, clock

    def configure(self, parser):
        parser.add_argument("--at", type=int, help="Evaluate at a Unix timestamp in seconds")
        parser.add_argument("--only", action="append", default=[], help="Metric to display, repeatable")
        parser.add_argument("--max-count", type=_budget, action="append", default=[])
        parser.add_argument("--max-percent", type=_budget, action="append", default=[])
        parser.add_argument("--json", action="store_true")

    def handle(self, args):
        now = int(self.clock()) if args.at is None else args.at
        if not 0 <= now <= 253402300799 or any(n > 100 for _, n in args.max_percent):
            self.error("Invalid timestamp or percentage")
            return 2
        with self.db.Session() as session:
            query = sync_call(self.scope, session)
            counts = sync_call(self.report, query, now=now)
        if not isinstance(counts, dict) or "total" not in counts or any(
            not isinstance(k, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", k)
            or type(v) is not int or v < 0 for k, v in counts.items()
        ):
            raise ValueError("Expected nonnegative report counts")
        total = counts["total"]
        if any(v > total for v in counts.values()):
            raise ValueError("Metric exceeds population")
        keys = list(dict.fromkeys(args.only or counts))
        if any(k not in counts for k in keys + [m for m, _ in args.max_count + args.max_percent]):
            self.error("Unknown report metric")
            return 2
        failed = {k for k, n in args.max_count if counts[k] > n}
        failed.update(k for k, n in args.max_percent if 100 * counts[k] > total * n)
        rows = {k: {"count": counts[k], "percent": round(100 * counts[k] / total, 2) if total else None}
                for k in keys}
        if args.json:
            self.info(json.dumps({"at": now, "total": total, "metrics": rows, "exceeded": sorted(failed)}))
        else:
            self.table(["Metric", "Count", "Percent"],
                       [[k, str(v["count"]), str(v["percent"]) if total else "-"] for k, v in rows.items()])
            if failed:
                self.error("Exceeded: " + ", ".join(sorted(failed)))
        return 1 if failed else 0
