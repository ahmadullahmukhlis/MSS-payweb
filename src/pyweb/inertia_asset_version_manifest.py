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

def validate_manifest(manifest):
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=1000:
        raise ValueError("Invalid asset manifest")
    for name,record in manifest.items():
        if not isinstance(name,str) or not name or not isinstance(record,dict):
            raise ValueError("Invalid asset entry")
        asset_path(record.get("file"))
        css=record.get("css",[])
        if not isinstance(css,list) or len(css)>100:
            raise ValueError("Invalid stylesheet list")
        for path in css:
            asset_path(path)
    return manifest

def asset_path(file):
    if not isinstance(file,str) or not file or len(file)>1024 or any(c in file for c in ("\\","?","#","%")) or any(ord(c)<32 or ord(c)==127 for c in file) or any(p in ("",".","..") for p in file.split("/")):
        raise ValueError("Invalid asset path")
    return local_url("/"+file)

def asset_version(manifest):
    validate_manifest(manifest)
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def entry_names(manifest):
    return tuple(sorted(validate_manifest(manifest)))

def entry_assets(manifest,entry):
    record=validate_manifest(manifest)[entry]
    return tuple(dict.fromkeys(asset_path(p) for p in [record["file"],*record.get("css",[])]))

def asset_inventory(manifest):
    return tuple(sorted({p for n in entry_names(manifest) for p in entry_assets(manifest,n)}))

def release_changes(previous,current):
    a,b=validate_manifest(previous),validate_manifest(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def release_report(manifest):
    return {"version":asset_version(manifest),"entries":entry_names(manifest),"assets":asset_inventory(manifest)}

def require_version(manifest,expected):
    version=asset_version(manifest)
    if expected!=version:
        raise ValueError("Asset version mismatch")
    return version

def checked_inertia(manifest,entry,*,expected=None,**options):
    validate_manifest(manifest)
    if expected is not None:
        require_version(manifest,expected)
    return versioned_inertia(manifest,entry,**options)
