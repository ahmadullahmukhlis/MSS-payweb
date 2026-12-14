"""Count scoped compatibility criteria; never infer parity from PR totals."""
import argparse
from collections import Counter
import json
from pathlib import Path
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

def summary(ledger,group=None):
    validate(ledger)
    items=[x for x in ledger["items"] if group is None or x["group"]==group]
    if not items:raise ValueError("Unknown acceptance group")
    counts=Counter(x["status"] for x in items)
    return {"target":ledger["target"],"criteria":len(items),"verified":counts["verified"],
            "remaining_acceptance":len(items)-counts["verified"],"states":{s:counts[s] for s in STATUSES},
            "groups":len({x["group"] for x in items})}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory",type=Path,default=Path(__file__).resolve().parents[1]/"docs/PARITY-ACCEPTANCE.json")
    parser.add_argument("--group")
    parser.add_argument("--require-complete",action="store_true")
    args=parser.parse_args(argv)
    result=summary(json.loads(args.inventory.read_text(encoding="utf-8")),args.group)
    print(json.dumps(result,indent=2))
    return int(args.require_complete and result["remaining_acceptance"]!=0)

if __name__=="__main__":raise SystemExit(main())
