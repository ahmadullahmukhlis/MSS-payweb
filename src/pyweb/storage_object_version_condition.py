import hashlib,hmac
from contextlib import nullcontext

def replace_if_digest(storage,name,data,expected,*,lock):
    if not isinstance(data,bytes) or not isinstance(expected,str) or len(expected)!=64:raise ValueError("Invalid replacement")
    with lock:
        with storage.open_read(name) as stream:
            digest=hashlib.file_digest(stream,"sha256").hexdigest()
        if not hmac.compare_digest(digest,expected):return False
        storage.put(name,data)
        return True

def validate_digest(value):
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):raise ValueError("Invalid digest")
    return value

def bounded_digest(storage,name,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824:raise ValueError("Invalid limit")
    digest=hashlib.sha256();size=0
    with storage.open_read(name) as stream:
        while chunk:=stream.read(min(65536,max_bytes-size+1)):
            size+=len(chunk)
            if size>max_bytes:raise ValueError("Object exceeds budget")
            digest.update(chunk)
    return {"sha256":digest.hexdigest(),"bytes":size}

def matches_digest(storage,name,expected,**limits):
    return hmac.compare_digest(validate_digest(expected),bounded_digest(storage,name,**limits)["sha256"])

def require_digest(storage,name,expected,**limits):
    if not matches_digest(storage,name,expected,**limits):raise ValueError("Object version mismatch")
    return True

def replacement_plan(data,expected,*,max_bytes=1048576):
    validate_digest(expected)
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824 or not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError("Invalid replacement")
    return {"expected":expected,"next":hashlib.sha256(data).hexdigest(),"bytes":len(data)}

def replace_bounded(storage,name,data,expected,*,lock,max_bytes=1048576):
    replacement_plan(data,expected,max_bytes=max_bytes)
    with lock:
        if not matches_digest(storage,name,expected,max_bytes=max_bytes):return False
        storage.put(name,data)
        return True

def replace_required(storage,name,data,expected,**options):
    if not replace_bounded(storage,name,data,expected,**options):raise ValueError("Object version mismatch")
    return True

def replace_authorized(storage,name,data,expected,*,actor,authorize,**options):
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:raise PermissionError("Replacement denied")
    return replace_bounded(storage,name,data,expected,**options)

def version_report(storage,name,expected,**limits):
    validate_digest(expected);row=bounded_digest(storage,name,**limits)
    return {"bytes":row["bytes"],"matches":hmac.compare_digest(row["sha256"],expected)}

def replace_report(storage,name,data,expected,*,lock,max_bytes=1048576):
    plan=replacement_plan(data,expected,max_bytes=max_bytes)
    applied=replace_bounded(storage,name,data,expected,lock=lock,max_bytes=max_bytes)
    return {"applied":applied,"bytes":plan["bytes"] if applied else 0}
