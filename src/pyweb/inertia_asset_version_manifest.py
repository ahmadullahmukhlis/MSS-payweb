import hashlib,json
from .inertia import Inertia,local_url
def versioned_inertia(manifest,entry,**options):
    if not isinstance(manifest,dict) or entry not in manifest:raise ValueError("Missing asset entry")
    record=manifest[entry]
    if not isinstance(record,dict) or not isinstance(record.get("file"),str):raise ValueError("Invalid asset record")
    file=record["file"]
    if file.startswith("/") or any(p in ("",".","..") for p in file.split("/")):raise ValueError("Invalid asset path")
    asset=local_url("/"+file)
    version=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return Inertia(asset_url=asset,version=version,**options)
