"""Check explicit source-file evidence references against a local checkout.

Prose evidence and PR numbers are not treated as proof of implementation.
"""
import argparse
import json
from pathlib import Path
import re
from parity_acceptance import validate, STATUSES

REFERENCE=re.compile(r"(?<![A-Za-z0-9_./-])(?:src|tests|scripts)/[A-Za-z0-9_./-]+\.(?:py|js|ts|json|tmpl)(?![A-Za-z0-9_./-])")

def audit_sources(ledger,root,*,required_statuses=()):
    validate(ledger)
    if not isinstance(required_statuses,(tuple,list)) or any(status not in STATUSES for status in required_statuses):
        raise ValueError("Invalid required source status")
    required=set(required_statuses)
    root=Path(root).resolve(strict=True)
    if not root.is_dir():raise ValueError("Expected checkout directory")
    rows=[]
    for item in ledger["items"]:
        references=tuple(dict.fromkeys(REFERENCE.findall(item["evidence"])))
        missing=[]
        for ref in references:
            try:
                path=(root/ref).resolve(strict=True)
                present=path.is_relative_to(root) and path.is_file()
            except (OSError,RuntimeError,ValueError):
                present=False
            if not present:
                missing.append(ref)
        rows.append({"id":item["id"],"references":list(references),"missing":missing,
                     "state":"missing" if missing else "present" if references else "not-explicit",
                     "required_reference_missing":item["status"] in required and not references})
    return {"criteria":len(rows),"missing_criteria":sum(row["state"]=="missing" for row in rows),
            "required_reference_missing":sum(row["required_reference_missing"] for row in rows),
            "no_explicit_reference":sum(row["state"]=="not-explicit" for row in rows),"items":rows}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory",type=Path)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--require-present",action="store_true")
    parser.add_argument("--require-reference-for",action="append",choices=STATUSES,default=[])
    args=parser.parse_args(argv)
    try:result=audit_sources(json.loads(args.inventory.read_text(encoding="utf-8")),args.root,required_statuses=args.require_reference_for)
    except (OSError,ValueError) as exc:parser.error(str(exc))
    print(json.dumps(result,indent=2))
    return int((args.require_present and result["missing_criteria"]>0) or result["required_reference_missing"]>0)

if __name__=="__main__":raise SystemExit(main())
