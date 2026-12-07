import hashlib
import json
from pathlib import Path
from .inertia import Inertia

def from_manifest(path,entry,*,asset_prefix="/assets/",**kwargs):
    if not asset_prefix.startswith("/") or asset_prefix.startswith("//") or not asset_prefix.endswith("/") or "\\" in asset_prefix or any(p in (".","..") for p in asset_prefix.split("/")):
        raise ValueError("Invalid asset prefix")
    with Path(path).open("rb") as file:
        raw=file.read(1048577)
    if len(raw)>1048576: raise ValueError("Manifest too large")
    manifest=json.loads(raw)
    asset=manifest[entry]["file"]
    if not isinstance(asset,str) or not asset or any(p in ("",".","..") for p in asset.split("/")) or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-" for c in asset):
        raise ValueError("Invalid manifest asset")
    return Inertia(asset_url=asset_prefix+asset,version=hashlib.sha256(raw).hexdigest(),**kwargs)
