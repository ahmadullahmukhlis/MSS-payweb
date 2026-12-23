from pathlib import Path,PurePosixPath
from itertools import islice

def verify_artifacts(root,required,*,max_file_bytes=52428800,max_total_bytes=536870912,maximum=10000):
    if any(type(v) is not int or v<1 for v in (max_file_bytes,max_total_bytes,maximum)) or maximum>100000 or isinstance(required,(str,bytes)):
        raise ValueError("Invalid artifact policy")
    names=list(islice(required,maximum+1))
    if not 1<=len(names)<=maximum:raise ValueError("Invalid artifact inventory")
    for name in names:
        if not isinstance(name,str) or not name or not name.isprintable() or "\\" in name:
            raise ValueError("Invalid artifact path")
        p=PurePosixPath(name)
        if p.is_absolute() or not p.parts or ".." in p.parts or p.as_posix()!=name:
            raise ValueError("Invalid artifact path")
    if len(set(names))!=len(names):raise ValueError("Duplicate artifact")
    root=Path(root).resolve()
    result={};total=0
    for name in names:
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Artifact outside build root")
        if not path.is_file():raise FileNotFoundError(name)
        size=path.stat().st_size
        if not 0<size<=max_file_bytes:raise ValueError("Invalid artifact size")
        total+=size
        if total>max_total_bytes:raise ValueError("Aggregate artifact budget exceeded")
        result[name]=size
    return result

def validate_artifact_names(names):
    from itertools import islice
    if isinstance(names,str):raise ValueError("Expected artifact names")
    names=tuple(islice(names,1001))
    if not 1<=len(names)<=1000 or any(not isinstance(n,str) or not n or "\\" in n or any(p in ("",".","..") for p in n.split("/")) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid artifact names")
    return names

def artifact_path(root,name):
    validate_artifact_names([name]);root=Path(root).resolve();path=(root/name).resolve()
    if not path.is_relative_to(root) or not path.is_file():raise ValueError("Invalid artifact")
    return path

def artifact_digest(root,name,*,max_bytes=52428800):
    import hashlib
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid byte budget")
    digest=hashlib.sha256();size=0
    with artifact_path(root,name).open("rb") as stream:
        while chunk:=stream.read(min(65536,max_bytes-size+1)):
            size+=len(chunk)
            if size>max_bytes:raise ValueError("Artifact exceeds budget")
            digest.update(chunk)
    if not size:raise ValueError("Empty artifact")
    return {"bytes":size,"sha256":digest.hexdigest()}

def artifact_manifest(root,names,*,max_file_bytes=52428800,max_total=104857600):
    if type(max_total) is not int or max_total<1:raise ValueError("Invalid total")
    result={};size=0
    for name in validate_artifact_names(names):
        row=artifact_digest(root,name,max_bytes=min(max_file_bytes,max_total-size))
        size+=row["bytes"];result[name]=row
    return result

def manifest_size(manifest):
    return sum(row["bytes"] for row in manifest.values())

def manifest_changes(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}

def verify_manifest(root,expected,**limits):
    return manifest_changes(expected,artifact_manifest(root,expected.keys(),**limits))

def require_manifest(root,expected,**limits):
    if any(verify_manifest(root,expected,**limits).values()):raise ValueError("Build manifest mismatch")
    return True

def manifest_json(manifest):
    import json
    return json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False)

def artifact_report(root,names,**limits):
    manifest=artifact_manifest(root,names,**limits)
    return {"count":len(manifest),"bytes":manifest_size(manifest),"manifest":manifest}

def validate_manifest(manifest):
    import re
    if not isinstance(manifest,dict): raise ValueError("invalid manifest")
    validate_artifact_names(manifest)
    for row in manifest.values():
        if not isinstance(row,dict) or set(row)!={"bytes","sha256"} or type(row["bytes"]) is not int or row["bytes"]<1 or not isinstance(row["sha256"],str) or not re.fullmatch("[a-f0-9]{64}",row["sha256"]): raise ValueError("invalid artifact entry")
    return manifest

def manifest_digest(manifest):
    import hashlib
    return hashlib.sha256(manifest_json(validate_manifest(manifest)).encode()).hexdigest()

def manifest_parse(raw):
    import json
    if not isinstance(raw,str) or len(raw.encode())>1048576: raise ValueError("invalid manifest data")
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs): raise ValueError("duplicate key")
        return result
    return validate_manifest(json.loads(raw,object_pairs_hook=unique))

def manifest_select(manifest,names):
    validate_manifest(manifest)
    return {name:dict(manifest[name]) for name in validate_artifact_names(names)}

def manifest_extensions(manifest):
    validate_manifest(manifest)
    result={}
    for name,row in manifest.items():
        suffix=PurePosixPath(name).suffix.lower()
        result[suffix]=result.get(suffix,0)+row["bytes"]
    return result

def manifest_require_budget(manifest,maximum):
    if type(maximum) is not int or maximum<1: raise ValueError("invalid budget")
    if manifest_size(validate_manifest(manifest))>maximum: raise ValueError("budget exceeded")
    return manifest

def manifest_require_names(manifest,names):
    if set(validate_manifest(manifest))!=set(validate_artifact_names(names)): raise ValueError("artifact inventory mismatch")
    return manifest

def manifest_verify_digest(manifest,expected):
    import hmac
    return hmac.compare_digest(manifest_digest(manifest),expected)

def manifest_read(path,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError("invalid limit")
    with Path(path).open("rb") as stream: raw=stream.read(maximum+1)
    if len(raw)>maximum: raise ValueError("manifest too large")
    return manifest_parse(raw.decode())

def manifest_verify_selected(root,manifest,names,**limits):
    return require_manifest(root,manifest_select(manifest,names),**limits)
