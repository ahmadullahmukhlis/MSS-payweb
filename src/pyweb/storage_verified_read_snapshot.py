import hashlib,hmac

def verified_read(storage,name,expected,*,max_bytes=1048576):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid limit")
    with storage.open_read(name) as stream:data=stream.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError("Object too large")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Object integrity mismatch")
    return data

def validate_digest(value):
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):raise ValueError("Invalid digest")
    return value

def validate_snapshot_limit(max_bytes):
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216:raise ValueError("Invalid snapshot budget")
    return max_bytes

def read_snapshot(storage,name,*,max_bytes=1048576):
    validate_snapshot_limit(max_bytes)
    with storage.open_read(name) as stream:raw=stream.read(max_bytes+1)
    if not isinstance(raw,bytes) or len(raw)>max_bytes:raise ValueError("Invalid or oversized object")
    return raw

def snapshot_manifest(raw):
    if not isinstance(raw,bytes):raise TypeError("Binary snapshot required")
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def require_snapshot(raw,expected,*,size=None):
    row=snapshot_manifest(raw)
    if size is not None and (type(size) is not int or size<0 or size!=row["bytes"]):raise ValueError("Object size mismatch")
    if not hmac.compare_digest(row["sha256"],validate_digest(expected)):raise ValueError("Object integrity mismatch")
    return raw

def read_verified(storage,name,expected,*,size=None,max_bytes=1048576):
    validate_digest(expected)
    return require_snapshot(read_snapshot(storage,name,max_bytes=max_bytes),expected,size=size)

def authorized_snapshot(storage,name,expected,*,actor,authorize,**limits):
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:raise PermissionError("Read denied")
    return read_verified(storage,name,expected,**limits)

def verified_report(storage,name,expected,**limits):
    return {**snapshot_manifest(read_verified(storage,name,expected,**limits)),"verified":True}

def snapshot_difference(previous,current):
    a,b=map(snapshot_manifest,(previous,current))
    return {"changed":not hmac.compare_digest(a["sha256"],b["sha256"]),"byte_delta":b["bytes"]-a["bytes"]}

def verified_batch(storage,entries,*,actor,authorize,max_bytes=1048576,max_total=16777216):
    validate_snapshot_limit(max_bytes);validate_snapshot_limit(max_total)
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100:raise ValueError("Invalid snapshot batch")
    names=[n for n,d in entries]
    if len(set(names))!=len(names):raise ValueError("Repeated object")
    result={};total=0
    for name,digest in entries:
        raw=authorized_snapshot(storage,name,digest,actor=actor,authorize=authorize,max_bytes=min(max_bytes,max_total-total))
        total+=len(raw);result[name]=raw
    return result
