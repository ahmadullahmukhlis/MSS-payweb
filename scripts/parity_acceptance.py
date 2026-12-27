"""Count scoped compatibility criteria; never infer parity from PR totals."""
import argparse
from collections import Counter
import json
from pathlib import Path
from urllib.parse import urlsplit
import re

STATUSES=("unassessed","gap","implemented-unverified","submitted-unverified","verified")
ID=re.compile(r"[a-z0-9][a-z0-9-]*\.[a-z0-9][a-z0-9-]*\Z")
SHA=re.compile(r"[0-9a-f]{40}\Z")
RUN=re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/[0-9]+\Z")

def validate(ledger):
    if not isinstance(ledger,dict) or ledger.get("schema_version")!=1 or not isinstance(ledger.get("items"),list) or not ledger["items"]:
        raise ValueError("Invalid acceptance inventory")
    if not isinstance(ledger.get("target"),str) or not ledger["target"].strip():
        raise ValueError("Explicit comparison target required")
    if type(ledger["schema_version"]) is not int:
        raise ValueError("Invalid schema version")
    seen=set()
    for item in ledger["items"]:
        if not isinstance(item,dict) or not isinstance(item.get("id"),str) or not ID.fullmatch(item["id"]) or item["id"] in seen:
            raise ValueError("Invalid or duplicate criterion identity")
        seen.add(item["id"])
        if item.get("group")!=item["id"].split(".",1)[0] or item.get("kind") not in ("core","package") or item.get("status") not in STATUSES:
            raise ValueError("Invalid criterion classification")
        for key in ("criterion","evidence"):
            if not isinstance(item.get(key),str) or not item[key].strip():
                raise ValueError("Missing criterion or evidence")
        if item["status"]=="verified":
            proof=item.get("verification")
            if not isinstance(proof,dict) or not isinstance(proof.get("commit"),str) or not SHA.fullmatch(proof["commit"]) or not isinstance(proof.get("run"),str) or not RUN.fullmatch(proof["run"]) or not isinstance(proof.get("checks"),str) or not proof["checks"].strip():
                raise ValueError("Verified criteria require commit, CI run and check evidence")
    return ledger

def select_items(ledger, *, group=None, kind=None, statuses=(), ids=()):
    """Select acceptance criteria without changing the original ledger."""
    validate(ledger)
    if kind is not None and kind not in ("core", "package"):
        raise ValueError("Unknown criterion kind")
    if set(statuses) - set(STATUSES):
        raise ValueError("Unknown criterion status")
    known = {item["id"] for item in ledger["items"]}
    if set(ids) - known:
        raise ValueError("Unknown criterion identity")
    if group is not None and group not in {item["group"] for item in ledger["items"]}:
        raise ValueError("Unknown acceptance group")
    return [item for item in ledger["items"] if
            (group is None or item["group"] == group) and
            (kind is None or item["kind"] == kind) and
            (not statuses or item["status"] in statuses) and
            (not ids or item["id"] in ids)]

def evidence_issues(ledger, repository):
    """Check that claimed verification runs belong to the intended repository."""
    validate(ledger)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Expected owner/repository")
    prefix = "/" + repository.casefold() + "/actions/runs/"
    return [{"id": item["id"], "reason": "verification run belongs to another repository"}
            for item in ledger["items"] if item["status"] == "verified" and
            not urlsplit(item["verification"]["run"]).path.casefold().startswith(prefix)]

def summary(ledger,group=None, *, kind=None, statuses=(), ids=()):
    items=select_items(ledger, group=group, kind=kind, statuses=statuses, ids=ids)
    if not items:raise ValueError("No matching acceptance criteria")
    counts=Counter(x["status"] for x in items)
    return {"target":ledger["target"],"criteria":len(items),"verified":counts["verified"],
            "remaining_acceptance":len(items)-counts["verified"],"states":{s:counts[s] for s in STATUSES},
            "groups":len({x["group"] for x in items})}

def progress_by_group(ledger):
    """Report independent acceptance baselines without treating submissions as verification."""
    validate(ledger)
    groups = {}
    for item in ledger["items"]:
        counts = groups.setdefault(item["group"], Counter())
        counts[item["status"]] += 1
    result = {}
    for group, counts in sorted(groups.items()):
        total = sum(counts.values())
        verified = counts["verified"]
        remaining = total - verified
        result[group] = {
            "criteria": total,
            "verified": verified,
            "remaining_acceptance": remaining,
            "verified_percent": round(100 * verified / total, 2),
            "next_minimum_verified": (remaining + 9) // 10,
            "states": {status: counts[status] for status in STATUSES},
        }
    return result


def load_inventory(path):
    """Read a bounded, unambiguous JSON ledger."""
    with Path(path).open("rb") as stream:
        raw=stream.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:
        raise ValueError("Acceptance inventory exceeds byte budget")
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise ValueError("Duplicate acceptance JSON field")
            result[key]=value
        return result
    def reject_constant(value):
        raise ValueError("Invalid JSON constant")
    try:
        return validate(json.loads(raw.decode("utf-8"),object_pairs_hook=unique_pairs,parse_constant=reject_constant))
    except (UnicodeError,RecursionError) as exc:
        raise ValueError("Invalid acceptance JSON") from exc


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory",type=Path,default=Path(__file__).resolve().parents[1]/"docs/PARITY-ACCEPTANCE.json")
    parser.add_argument("--group")
    parser.add_argument("--kind", choices=("core", "package"))
    parser.add_argument("--status", action="append", choices=STATUSES, default=[])
    parser.add_argument("--id", action="append", default=[])
    parser.add_argument("--progress-by-group", action="store_true", help="Show independent group baselines and next 10% targets")
    parser.add_argument("--list", action="store_true", help="Include matching criteria")
    parser.add_argument("--repository", help="Reject verification evidence from another repository")
    parser.add_argument("--require-complete",action="store_true")
    args=parser.parse_args(argv)
    try:
        ledger=load_inventory(args.inventory)
        filters=dict(group=args.group, kind=args.kind, statuses=args.status, ids=args.id)
        result=summary(ledger, **filters)
        if args.progress_by_group:
            selected = select_items(ledger, **filters)
            result["group_progress"] = progress_by_group({**ledger, "items": selected})
        if args.require_complete:
            baseline=summary(ledger,group=args.group,kind=args.kind,ids=args.id)
            result["completion_gate"]={"criteria":baseline["criteria"],"remaining_acceptance":baseline["remaining_acceptance"]}
        if args.list:
            result["items"]=select_items(ledger, **filters)
        if args.repository:
            result["evidence_issues"]=evidence_issues(ledger, args.repository)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result,indent=2))
    return int(bool(result.get("evidence_issues")) or (args.require_complete and result["completion_gate"]["remaining_acceptance"]!=0))

if __name__=="__main__":raise SystemExit(main())
