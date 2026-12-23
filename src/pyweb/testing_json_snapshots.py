import json
import hashlib
import os
import tempfile
from pathlib import Path
from copy import deepcopy

def snapshot_name(name):
    if not isinstance(name,str) or not name or len(name)>128 or any(not(c.isascii() and (c.isalnum() or c in "_-")) for c in name): raise ValueError("Invalid snapshot name")
    return name+".json"

def redact(value,paths):
    result=deepcopy(value)
    for path in paths:
        if not isinstance(path,(list,tuple)) or not path: raise ValueError("Invalid redaction path")
        obj=result
        for key in path[:-1]:
            obj=obj[key]
        obj[path[-1]]="[redacted]"
    return result

def snapshot_bytes(value,*,maximum=1048576,redactions=()):
    if type(maximum) is not int or not 1<=maximum<=16777216: raise ValueError("Invalid snapshot budget")
    raw=(json.dumps(redact(value,redactions),sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
    if len(raw)>maximum: raise ValueError("Snapshot exceeds budget")
    return raw

def snapshot_digest(value,**options):
    return hashlib.sha256(snapshot_bytes(value,**options)).hexdigest()

def snapshot_path(root,name):
    root=Path(root).resolve(strict=True)
    path=root/snapshot_name(name)
    if path.is_symlink(): raise ValueError("Symbolic snapshot path")
    return path

def read_snapshot(root,name,*,maximum=1048576):
    path=snapshot_path(root,name)
    with path.open("rb") as handle: raw=handle.read(maximum+1)
    if len(raw)>maximum: raise ValueError("Snapshot exceeds budget")
    return json.loads(raw)

def write_snapshot(root,name,value,*,update=False,**options):
    if update is not True: raise PermissionError("Explicit snapshot update required")
    path=snapshot_path(root,name)
    data=snapshot_bytes(value,**options)
    fd,temp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as handle:
            handle.write(data);handle.flush();os.fsync(handle.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return path

def assert_snapshot(root,name,value,**options):
    expected=read_snapshot(root,name,maximum=options.get("maximum",1048576))
    actual=json.loads(snapshot_bytes(value,**options))
    if expected!=actual or snapshot_bytes(expected)!=snapshot_bytes(actual):
        raise AssertionError("JSON snapshot mismatch: "+snapshot_name(name))
    return actual

def snapshot_status(root,name,value,**options):
    try: assert_snapshot(root,name,value,**options)
    except FileNotFoundError:return "missing"
    except AssertionError:return "changed"
    return "matched"

def snapshot_inventory(root):
    root=Path(root).resolve(strict=True)
    return tuple(sorted(p.stem for p in root.glob("*.json") if p.is_file() and not p.is_symlink()))
