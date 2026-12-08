import hashlib
import hmac

def verify_download(chunks,expected,write,*,max_bytes=104857600):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256 digest")
    if not callable(write) or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid download configuration")
    digest=hashlib.sha256()
    total=0
    for chunk in chunks:
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        total+=len(chunk)
        if total>max_bytes:raise ValueError("Download exceeds limit")
        digest.update(chunk)
        write(chunk)
    if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError("Download integrity failure")
    return total
