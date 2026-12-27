"""Compare two acceptance inventories without silently changing the baseline."""
import argparse
import json
from pathlib import Path
from parity_acceptance import validate

def compare(previous, current):
    validate(previous)
    validate(current)
    if previous["target"] != current["target"]:
        raise ValueError("Comparison target changed")
    before={row["id"]:row for row in previous["items"]}
    after={row["id"]:row for row in current["items"]}
    shared=sorted(before.keys() & after.keys())
    changed=[key for key in shared if before[key]["status"] != after[key]["status"]]
    regressions=[key for key in shared if before[key]["status"]=="verified" and after[key]["status"]!="verified"]
    removed=sorted(before.keys()-after.keys())
    redefined=[key for key in shared if any(before[key][field]!=after[key][field] for field in ("criterion","kind","group"))]
    proof_changes=[key for key in shared if before[key]["status"]==after[key]["status"]=="verified" and before[key]["verification"]!=after[key]["verification"]]
    return {"verification_changes":[{"id":key,"before":before[key]["verification"],"after":after[key]["verification"]} for key in proof_changes],"added":sorted(after.keys()-before.keys()),"removed":removed,
            "redefined":redefined,"status_changes":[{"id":key,"before":before[key]["status"],"after":after[key]["status"]} for key in changed],
            "newly_verified":[key for key in changed if after[key]["status"]=="verified" and key not in redefined],
            "lost_verification":regressions,
            "verified_removed":[key for key in removed if before[key]["status"]=="verified"],
            "verified_redefined":[key for key in redefined if before[key]["status"]=="verified"]}

def advancement(previous,current,*,minimum_percent=10,group=None):
    """Measure newly verified existing criteria against the original remaining work."""
    if type(minimum_percent) is not int or not 1<=minimum_percent<=100:
        raise ValueError("Invalid minimum percentage")
    validate(previous)
    validate(current)
    if group is not None:
        if not isinstance(group,str) or group not in {row["group"] for row in previous["items"]}:
            raise ValueError("Unknown baseline group")
        previous={**previous,"items":[row for row in previous["items"] if row["group"]==group]}
        current={**current,"items":[row for row in current["items"] if row["group"]==group]}
        if not current["items"]:
            raise ValueError("Baseline group removed")
    changes=compare(previous,current)
    remaining=sum(row["status"]!="verified" for row in previous["items"])
    required=(remaining*minimum_percent+99)//100
    achieved=len(changes["newly_verified"])
    stable=not any(changes[key] for key in ("removed","redefined","lost_verification"))
    return {"previous_remaining":remaining,"required":required,"achieved":achieved,
            "baseline_stable":stable,"passed":stable and achieved>=required}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("current",type=Path)
    parser.add_argument("--require-no-regression",action="store_true")
    parser.add_argument("--minimum-progress",type=int)
    parser.add_argument("--progress-group",help="Limit advancement calculation to one acceptance group")
    args=parser.parse_args(argv)
    try:
        previous=json.loads(args.previous.read_text(encoding="utf-8"))
        current=json.loads(args.current.read_text(encoding="utf-8"))
        if args.progress_group is not None and args.minimum_progress is None:raise ValueError("Progress group requires minimum progress")
        result=compare(previous,current)
        if args.minimum_progress is not None:result["advancement"]=advancement(previous,current,minimum_percent=args.minimum_progress,group=args.progress_group)
    except (OSError,ValueError) as exc:parser.error(str(exc))
    print(json.dumps(result,indent=2))
    return int((args.require_no_regression and any(result[k] for k in ("lost_verification","verified_removed","verified_redefined"))) or ("advancement" in result and not result["advancement"]["passed"]))

if __name__=="__main__":raise SystemExit(main())
