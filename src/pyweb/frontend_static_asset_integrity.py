import base64,hashlib
from pathlib import Path

def integrity_manifest(root,paths,*,max_bytes=16777216,max_total=67108864):
    return bounded_manifest(root,paths,max_bytes=max_bytes,max_total=max_total)

def validate_asset_names(paths):
    import re
    from itertools import islice
    if isinstance(paths,(str,bytes)):raise ValueError("Expected asset collection")
    try:rows=tuple(islice(iter(paths),1001))
    except TypeError:raise ValueError("Expected asset collection") from None
    if not rows or len(rows)>1000 or any(not isinstance(p,str) or len(p)>1024 or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",p) or any(s in (".","..") for s in p.split("/")) for p in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid asset inventory")
    return tuple(sorted(rows))

def validate_sri(value):
    if not isinstance(value,str) or len(value)!=71 or not value.startswith("sha384-"):raise ValueError("Invalid integrity value")
    try:raw=base64.b64decode(value[7:],validate=True)
    except ValueError:raise ValueError("Invalid integrity value") from None
    if len(raw)!=48 or base64.b64encode(raw).decode()!=value[7:]:raise ValueError("Invalid integrity value")
    return value

def bounded_manifest(root,paths,*,max_bytes=16777216,max_total=67108864):
    if any(type(v) is not int or not 1<=v<=1073741824 for v in (max_bytes,max_total)):raise ValueError("Invalid budget")
    root=Path(root).resolve(strict=True);total=0;result={}
    for name in validate_asset_names(paths):
        path=(root/name).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():raise ValueError("Invalid asset")
        digest=hashlib.sha384();size=0
        import os,stat
        with path.open("rb") as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>min(max_bytes,max_total-total):raise ValueError("Asset exceeds budget")
            while chunk:=stream.read(min(65536,max_bytes-size+1,max_total-total+1)):
                size+=len(chunk);total+=len(chunk)
                if size>max_bytes or total>max_total:raise ValueError("Asset exceeds budget")
                digest.update(chunk)
            after=os.fstat(stream.fileno())
            if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns) or size!=after.st_size:raise ValueError("Asset changed during hashing")
        result[name]="sha384-"+base64.b64encode(digest.digest()).decode()
    return result

def validate_manifest(manifest):
    if not isinstance(manifest,dict):raise ValueError("Expected manifest")
    return {name:validate_sri(manifest[name]) for name in validate_asset_names(manifest)}

def verify_assets(root,manifest,**limits):
    import hmac
    expected=validate_manifest(manifest);root=Path(root).resolve(strict=True)
    present=[]
    for name in expected:
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Asset outside root")
        if path.exists():present.append(name)
    actual=bounded_manifest(root,present,**limits) if present else {}
    return tuple(k for k in expected if k not in actual or not hmac.compare_digest(expected[k],actual[k]))

def require_integrity(root,manifest,**limits):
    if verify_assets(root,manifest,**limits):raise ValueError("Asset integrity mismatch")
    return True

def integrity_changes(previous,current):
    a,b=map(validate_manifest,(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def manifest_json(manifest):
    import json
    return json.dumps(validate_manifest(manifest),sort_keys=True,separators=(",",":"))

def asset_tag(name,manifest,*,prefix="/assets/"):
    import re
    from html import escape
    name=validate_asset_names([name])[0]
    if not isinstance(prefix,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)+",prefix):raise ValueError("Invalid prefix")
    sri=validate_manifest(manifest)[name];url=escape(prefix+name,quote=True)
    if name.endswith(".js"):return f'<script type="module" src="{url}" integrity="{sri}" crossorigin="anonymous"></script>'
    if name.endswith(".css"):return f'<link rel="stylesheet" href="{url}" integrity="{sri}" crossorigin="anonymous">'
    raise ValueError("Unsupported asset tag")

def release_tags(names,manifest,*,prefix="/assets/"):
    names=validate_asset_names(names)
    return tuple(asset_tag(n,manifest,prefix=prefix) for n in names)

def integrity_digest(manifest):
    return hashlib.sha256(manifest_json(manifest).encode()).hexdigest()

def integrity_snapshot(root,paths,**limits):
    manifest=bounded_manifest(root,paths,**limits)
    return {"manifest":manifest,"digest":integrity_digest(manifest)}

def integrity_validate_snapshot(snapshot):
    import hmac,re
    if not isinstance(snapshot,dict) or set(snapshot)!={"manifest","digest"} or not isinstance(snapshot["digest"],str) or not re.fullmatch(r"[0-9a-f]{64}",snapshot["digest"]):raise ValueError("Invalid snapshot")
    manifest=validate_manifest(snapshot["manifest"])
    if not hmac.compare_digest(integrity_digest(manifest),snapshot["digest"]):raise ValueError("Invalid snapshot digest")
    return manifest

def integrity_verify_snapshot(root,snapshot,**limits):
    return verify_assets(root,integrity_validate_snapshot(snapshot),**limits)

def integrity_release_report(root,snapshot,**limits):
    manifest=integrity_validate_snapshot(snapshot);mismatches=verify_assets(root,manifest,**limits)
    return {"assets":len(manifest),"mismatches":mismatches,"valid":not mismatches}

def integrity_require_snapshot(root,snapshot,**limits):
    if integrity_verify_snapshot(root,snapshot,**limits):raise ValueError("Release integrity failed")
    return True

def integrity_select(manifest,names):
    rows=validate_manifest(manifest)
    return {k:rows[k] for k in validate_asset_names(names)}

def integrity_preload_tag(name,manifest,*,prefix="/assets/"):
    import re
    name=validate_asset_names([name])[0]
    if not isinstance(prefix,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)+",prefix):raise ValueError("Invalid prefix")
    sri=validate_manifest(manifest)[name]
    if name.endswith(".js"):return f'<link rel="modulepreload" href="{prefix+name}" integrity="{sri}" crossorigin="anonymous">'
    if name.endswith(".css"):return f'<link rel="preload" as="style" href="{prefix+name}" integrity="{sri}" crossorigin="anonymous">'
    raise ValueError("Unsupported preload asset")

def integrity_preload_tags(names,manifest,**options):
    return tuple(integrity_preload_tag(n,manifest,**options) for n in validate_asset_names(names))

def integrity_release_changes(previous,current):
    a,b=map(integrity_validate_snapshot,(previous,current))
    return {**integrity_changes(a,b),"digest_changed":integrity_digest(a)!=integrity_digest(b)}
