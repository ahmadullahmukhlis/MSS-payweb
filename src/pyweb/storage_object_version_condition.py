import hashlib,hmac,re

def replace_if_digest(storage,name,data,expected,*,lock,max_bytes=None):
    if not isinstance(data,bytes) or not isinstance(expected,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",expected) or (max_bytes is not None and (type(max_bytes) is not int or max_bytes<0 or len(data)>max_bytes)):raise ValueError("Invalid replacement")
    with lock:
        digest=hashlib.sha256();size=0
        with storage.open_read(name) as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                size+=len(chunk)
                if max_bytes is not None and size>max_bytes:raise ValueError("Existing object exceeds budget")
                digest.update(chunk)
        if not hmac.compare_digest(digest.hexdigest(),expected.lower()):return False
        storage.put(name,data)
        return True

def validate_digest(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    return expected

def bounded_read(storage,name,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte budget")
    with storage.open_read(name) as stream:data=stream.read(max_bytes+1)
    if not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError("Object exceeds budget")
    return data

def object_digest(storage,name,*,max_bytes=1048576):
    return hashlib.sha256(bounded_read(storage,name,max_bytes=max_bytes)).hexdigest()

def matches_version(storage,name,expected,*,max_bytes=1048576):
    return hmac.compare_digest(validate_digest(expected),object_digest(storage,name,max_bytes=max_bytes))

def version_report(storage,name,*,max_bytes=1048576):
    data=bounded_read(storage,name,max_bytes=max_bytes)
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def require_version(storage,name,expected,*,max_bytes=1048576):
    if not matches_version(storage,name,expected,max_bytes=max_bytes):raise RuntimeError("Version conflict")
    return expected

def replace_checked(storage,name,data,expected,*,lock,max_bytes=1048576):
    validate_digest(expected)
    if type(max_bytes) is not int or max_bytes<0 or not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError("Invalid replacement")
    with lock:
        if not matches_version(storage,name,expected,max_bytes=max_bytes):return False
        storage.put(name,data)
        return True

def transform_if_digest(storage,name,transform,expected,*,lock,max_bytes=1048576):
    validate_digest(expected)
    if not callable(transform):raise TypeError("Transform required")
    with lock:
        data=bounded_read(storage,name,max_bytes=max_bytes)
        if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):return None
        replacement=transform(data)
        if not isinstance(replacement,bytes) or len(replacement)>max_bytes:raise ValueError("Invalid replacement")
        storage.put(name,replacement)
        return hashlib.sha256(replacement).hexdigest()

def replace_or_conflict(storage,name,data,expected,**options):
    if not replace_checked(storage,name,data,expected,**options):raise RuntimeError("Version conflict")
    return hashlib.sha256(data).hexdigest()

def append_if_digest(storage,name,suffix,expected,**options):
    if not isinstance(suffix,bytes):raise TypeError("Expected bytes")
    return transform_if_digest(storage,name,lambda data:data+suffix,expected,**options)

