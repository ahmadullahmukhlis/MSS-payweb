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
    payload=public_snapshot(settings)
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
    data=validate_snapshot(json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs))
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


def snapshot_decode(raw):
    if not isinstance(raw,bytes) or len(raw)>65536:raise ValueError('Invalid snapshot bytes')
    return validate_snapshot(json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs))


def snapshot_verified(path,expected_digest):
    import re,hmac
    if not isinstance(expected_digest,str) or not re.fullmatch(r'[0-9a-f]{64}',expected_digest):raise ValueError('Invalid digest')
    row=read_snapshot(path)
    if not hmac.compare_digest(snapshot_digest(row),expected_digest):raise ValueError('Snapshot integrity mismatch')
    return row


def snapshot_to_settings(data,*,database_url):
    row=validate_snapshot(data)
    if not isinstance(database_url,str) or not database_url:raise ValueError('Database URL required')
    return Settings(name=row['name'],environment=row['environment'],debug=row['debug'],database_url=database_url,cors_origins=tuple(row['cors_origins']))


def snapshot_load_verified(path,expected_digest,*,database_url):
    return snapshot_to_settings(snapshot_verified(path,expected_digest),database_url=database_url)


def snapshot_compare_write(path,expected_digest,current,*,lock):
    with lock:
        snapshot_verified(path,expected_digest);data=validate_snapshot(current);write_snapshot(data,path)
        return snapshot_digest(data)


def snapshot_public_diff(before,after):
    a,b=map(validate_snapshot,(before,after));changed=snapshot_changes(a,b)
    return {'changed':changed,'critical':tuple(k for k in changed if k in ('environment','debug'))}


def snapshot_release_gate(expected,actual):
    report=snapshot_public_diff(expected,actual)
    if report['critical']:raise RuntimeError('Critical snapshot drift')
    return report


def snapshot_inventory(documents):
    if not isinstance(documents,dict) or len(documents)>100 or any(not isinstance(k,str) or not k for k in documents):raise ValueError('Invalid inventory')
    return {k:snapshot_report(v) for k,v in documents.items()}


def snapshot_fleet_gate(expected,documents):
    snapshot_inventory(documents);rows={k:snapshot_public_diff(expected,v) for k,v in documents.items()}
    return {'ready':all(not v['critical'] for v in rows.values()),'nodes':rows}


def snapshot_check_file(path,expected):
    return snapshot_public_diff(expected,read_snapshot(path))
