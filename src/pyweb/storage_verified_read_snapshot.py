import hashlib,hmac

def verified_read(storage,name,expected,*,max_bytes=1048576):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid limit")
    with storage.open_read(name) as stream:data=stream.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError("Object too large")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Object integrity mismatch")
    return data
