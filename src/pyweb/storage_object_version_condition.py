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
