import hashlib,hmac

def put_verified(storage,name,chunks,expected_sha256,*,max_bytes,expected_bytes=None,overwrite=True):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0 or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)) or type(overwrite) is not bool:raise ValueError("Invalid upload policy")
    digest=hashlib.sha256()
    def verified():
        size=0
        for chunk in chunks:
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            size+=len(chunk)
            if size>max_bytes or (expected_bytes is not None and size>expected_bytes):raise ValueError("Upload exceeds budget")
            digest.update(chunk)
            yield chunk
        if expected_bytes is not None and size!=expected_bytes:raise ValueError("Upload length mismatch")
        if not hmac.compare_digest(digest.hexdigest(),expected_sha256):raise ValueError("Checksum mismatch")
    if overwrite:return storage.put_stream(name,verified(),max_bytes=max_bytes)
    return storage.put_stream(name,verified(),max_bytes=max_bytes,overwrite=False)
