"""Validate exported GitHub Actions evidence against recorded acceptance proofs."""
import argparse
import json
from pathlib import Path
from parity_acceptance import validate, evidence_issues

def normalize_runs(export):
    """Accept a list or a complete GitHub REST workflow-runs response."""
    if isinstance(export,dict):
        total=export.get("total_count")
        rows=export.get("workflow_runs")
        if type(total) is not int or not isinstance(rows,list) or total!=len(rows):
            raise ValueError("Incomplete or invalid workflow export")
        export=rows
    if not isinstance(export,list) or len(export)>10000:
        raise ValueError("Expected bounded workflow run inventory")
    return export


def audit(ledger, repository, runs, *, workflow_paths=()):
    if not isinstance(workflow_paths,(tuple,list)) or len(workflow_paths)>100 or any(not isinstance(p,str) or not p.startswith(".github/workflows/") or "/" in p.removeprefix(".github/workflows/") or not p.endswith((".yml",".yaml")) for p in workflow_paths):
        raise ValueError("Invalid workflow allowlist")
    approved=frozenset(workflow_paths)
    validate(ledger)
    issues=evidence_issues(ledger,repository)
    runs=normalize_runs(runs)
    if not isinstance(runs,list) or len(runs)>10000:
        raise ValueError("Expected bounded workflow run inventory")
    indexed={}
    for run in runs:
        if not isinstance(run,dict) or type(run.get("id")) is not int or run["id"]<=0 or run["id"] in indexed:
            raise ValueError("Invalid or duplicate workflow run")
        indexed[run["id"]]=run
    for item in ledger["items"]:
        if item["status"]!="verified":continue
        proof=item["verification"]
        run=indexed.get(int(proof["run"].rsplit("/",1)[-1]))
        reason=None
        if run is None:reason="Workflow run missing"
        elif run.get("html_url")!=proof["run"]:reason="Workflow URL mismatch"
        elif run.get("head_sha")!=proof["commit"]:reason="Workflow commit mismatch"
        elif run.get("status")!="completed" or run.get("conclusion")!="success":reason="Workflow not successfully completed"
        elif approved and run.get("path") not in approved:reason="Workflow not approved"
        if reason:issues.append({"id":item["id"],"reason":reason})
    return issues

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory",type=Path)
    parser.add_argument("runs",type=Path)
    parser.add_argument("--repository",required=True)
    parser.add_argument("--workflow",action="append",default=[],help="Approved workflow path; repeat to allow multiple")
    args=parser.parse_args(argv)
    try:
        ledger=json.loads(args.inventory.read_text(encoding="utf-8"))
        runs=json.loads(args.runs.read_text(encoding="utf-8"))
        issues=audit(ledger,args.repository,runs,workflow_paths=args.workflow)
    except (OSError,ValueError) as exc:parser.error(str(exc))
    print(json.dumps({"issues":issues,"valid":not issues},indent=2))
    return int(bool(issues))

if __name__=="__main__":raise SystemExit(main())
