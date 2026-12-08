import hashlib,hmac

def put_verified(storage,name,chunks,expected_sha256,*,max_bytes):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    digest=hashlib.sha256()
    def verified():
        for chunk in chunks:
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            digest.update(chunk)
            yield chunk
        if not hmac.compare_digest(digest.hexdigest(),expected_sha256):raise ValueError("Checksum mismatch")
    return storage.put_stream(name,verified(),max_bytes=max_bytes)
