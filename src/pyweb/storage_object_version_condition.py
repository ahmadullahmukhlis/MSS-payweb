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
