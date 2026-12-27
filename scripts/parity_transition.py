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

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("current",type=Path)
    parser.add_argument("--require-no-regression",action="store_true")
    args=parser.parse_args(argv)
    try:
        result=compare(json.loads(args.previous.read_text(encoding="utf-8")),json.loads(args.current.read_text(encoding="utf-8")))
    except (OSError,ValueError) as exc:parser.error(str(exc))
    print(json.dumps(result,indent=2))
    return int(args.require_no_regression and any(result[k] for k in ("lost_verification","verified_removed","verified_redefined")))

if __name__=="__main__":raise SystemExit(main())
