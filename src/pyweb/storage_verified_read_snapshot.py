import hashlib,hmac

def verified_read(storage,name,expected,*,max_bytes=1048576,expected_bytes=None):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    if type(max_bytes) is not int or not 0<=max_bytes<=2**31-2 or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)):raise ValueError("Invalid limit")
    digest=hashlib.sha256();data=bytearray()
    with storage.open_read(name) as stream:
        while True:
            size=min(65536,max_bytes-len(data)+1)
            chunk=stream.read(size)
            if not isinstance(chunk,bytes) or len(chunk)>size:raise IOError("Invalid storage read")
            if not chunk:break
            if len(data)+len(chunk)>max_bytes or (expected_bytes is not None and len(data)+len(chunk)>expected_bytes):raise ValueError("Object too large")
            digest.update(chunk);data.extend(chunk)
    if expected_bytes is not None and len(data)!=expected_bytes:raise ValueError("Object length mismatch")
    if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError("Object integrity mismatch")
    return bytes(data)
