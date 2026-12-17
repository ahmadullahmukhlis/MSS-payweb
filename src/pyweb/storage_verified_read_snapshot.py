import hashlib,hmac

def verified_read(storage,name,expected,*,max_bytes=1048576):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid limit")
    with storage.open_read(name) as stream:data=stream.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError("Object too large")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Object integrity mismatch")
    return data

def validate_digest(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    return expected

def snapshot(storage,name,*,max_bytes=1048576):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid limit")
    with storage.open_read(name) as stream:data=stream.read(max_bytes+1)
    if not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError("Invalid or oversized object")
    return {"data":data,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def matches_digest(data,expected):
    if not isinstance(data,bytes):raise TypeError("Expected bytes")
    return hmac.compare_digest(hashlib.sha256(data).hexdigest(),validate_digest(expected))

def require_digest(data,expected):
    if not matches_digest(data,expected):raise ValueError("Object integrity mismatch")
    return data

def verified_text(storage,name,expected,*,max_bytes=1048576):
    return verified_read(storage,name,expected,max_bytes=max_bytes).decode("utf-8",errors="strict")

def verified_json(storage,name,expected,*,max_bytes=1048576):
    import json
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite JSON")
    import math
    def number(value):
        parsed=float(value)
        if not math.isfinite(parsed):raise ValueError("Nonfinite JSON")
        return parsed
    return json.loads(verified_text(storage,name,expected,max_bytes=max_bytes),object_pairs_hook=pairs,parse_constant=reject,parse_float=number)

def verified_slice(storage,name,expected,*,start,end,max_bytes=1048576):
    if type(start) is not int or type(end) is not int or not 0<=start<=end:raise ValueError("Invalid slice")
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    if end>len(data):raise ValueError("Slice outside object")
    return data[start:end]

def verified_metadata(storage,name,expected,*,max_bytes=1048576):
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    return {"bytes":len(data),"sha256":expected}

def compare_snapshots(left,right):
    return hmac.compare_digest(validate_digest(left["sha256"]),validate_digest(right["sha256"])) and left["bytes"]==right["bytes"]

def require_snapshot_size(storage,name,expected,*,size,max_bytes=1048576):
    if type(size) is not int or size<0:raise ValueError("Invalid expected size")
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    if len(data)!=size:raise ValueError("Object size mismatch")
    return data

