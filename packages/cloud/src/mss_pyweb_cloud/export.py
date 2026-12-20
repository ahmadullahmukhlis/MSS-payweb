"""Generate a Kubernetes List for review; do not contact a cluster."""
import json
from pathlib import Path
from pyweb.cloud import Workload
from pyweb.cloud_scaling import manifests

def write_workload(workload,output,*,scaling=None):
    if not isinstance(workload,Workload):raise TypeError("Workload required")
    if scaling is not None and (not isinstance(scaling,dict) or not set(scaling)<={"minimum","maximum","cpu_percent","min_available"}):
        raise ValueError("Invalid scaling configuration")
    target=Path(output)
    if target.suffix!=".json":raise ValueError("Expected JSON output")
    resources=workload.manifests() if scaling is None else manifests(workload,**scaling)
    raw=json.dumps({"apiVersion":"v1","kind":"List","items":resources},indent=2,sort_keys=True,allow_nan=False)+"\n"
    with target.open("x",encoding="utf-8") as stream:stream.write(raw)
    return target
