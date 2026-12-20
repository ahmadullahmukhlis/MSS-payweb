import json
import os
import tempfile
from pathlib import Path
from .config import Settings

def _validate(data):
    if not isinstance(data,dict) or set(data)!={"name","environment","debug","cors_origins"} or type(data["debug"]) is not bool or not all(isinstance(data[k],str) for k in ("name","environment")) or not isinstance(data["cors_origins"],list) or not all(isinstance(x,str) for x in data["cors_origins"]):raise ValueError("Invalid snapshot")
    return data

def _pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("Duplicate snapshot key")
        result[k]=v
    return result

def save(settings,path):
    path=Path(path)
    payload=_validate({"name":settings.name,"environment":settings.environment,"debug":settings.debug,"cors_origins":list(settings.cors_origins)})
    raw=json.dumps(payload,allow_nan=False,ensure_ascii=False).encode("utf-8")
    if len(raw)>65536:raise ValueError("Snapshot too large")
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix=".config-")
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(raw);file.flush();os.fsync(file.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def load(path,*,database_url):
    with Path(path).open("rb") as file:raw=file.read(65537)
    if len(raw)>65536:raise ValueError("Snapshot too large")
    data=_validate(json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs))
    return Settings(name=data["name"],environment=data["environment"],debug=data["debug"],database_url=database_url,cors_origins=tuple(data["cors_origins"]))

def public_snapshot(settings):
    return validate_snapshot({"name":settings.name,"environment":settings.environment,"debug":settings.debug,"cors_origins":list(settings.cors_origins)})

def validate_snapshot(data):
    if not isinstance(data,dict) or set(data)!={"name","environment","debug","cors_origins"} or type(data["debug"]) is not bool or any(not isinstance(data[k],str) or not 1<=len(data[k])<=512 for k in ("name","environment")) or not isinstance(data["cors_origins"],list) or len(data["cors_origins"])>100 or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in data["cors_origins"]):
        raise ValueError("Invalid snapshot")
    return {**data,"cors_origins":list(data["cors_origins"])}

def snapshot_bytes(data):
    raw=json.dumps(validate_snapshot(data),sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(raw)>65536:
        raise ValueError("Snapshot too large")
    return raw

def snapshot_digest(data):
    import hashlib
    return hashlib.sha256(snapshot_bytes(data)).hexdigest()

def read_snapshot(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(65537)
    if len(raw)>65536:
        raise ValueError("Snapshot too large")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:
                raise ValueError("Duplicate snapshot field")
            result[k]=v
        return result
    return validate_snapshot(json.loads(raw.decode("utf-8"),object_pairs_hook=pairs))

def snapshot_changes(previous,current):
    a,b=validate_snapshot(previous),validate_snapshot(current)
    return tuple(sorted(k for k in a if a[k]!=b[k]))

def write_snapshot(data,path):
    raw=snapshot_bytes(data);path=Path(path)
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix=".config-")
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return path

def snapshot_matches(path,expected):
    return read_snapshot(path)==validate_snapshot(expected)

def require_snapshot(path,expected):
    if not snapshot_matches(path,expected):
        raise ValueError("Snapshot mismatch")
    return True

def snapshot_report(data):
    return {"fields":tuple(sorted(validate_snapshot(data))),"bytes":len(snapshot_bytes(data)),"sha256":snapshot_digest(data)}
