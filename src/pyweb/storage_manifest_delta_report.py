"""Compare checksum inventories without reading or deleting storage objects."""
import re

def _validate(rows,maximum):
    if not isinstance(rows,dict) or len(rows)>maximum:
        raise ValueError("Invalid manifest")
    for name,row in rows.items():
        if not isinstance(name,str) or not 1<=len(name)<=1024 or not isinstance(row,dict) or set(row)!={"size","sha256"}:
            raise ValueError("Invalid manifest entry")
        if type(row["size"]) is not int or not 0<=row["size"]<=2**63-1 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]):
            raise ValueError("Invalid manifest metadata")

def manifest_delta(before,after,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid inventory limit")
    _validate(before,maximum)
    _validate(after,maximum)
    common=before.keys()&after.keys()
    return {"added":tuple(sorted(after.keys()-before.keys())),
            "removed":tuple(sorted(before.keys()-after.keys())),
            "changed":tuple(sorted(k for k in common if before[k]!=after[k])),
            "unchanged":tuple(sorted(k for k in common if before[k]==after[k])),
            "net_bytes":sum(v["size"] for v in after.values())-sum(v["size"] for v in before.values())}
