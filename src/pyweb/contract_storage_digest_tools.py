import hashlib
import hmac

def sha256_hex(data):
    if type(data) is not bytes:
        raise ValueError("Expected bytes")
    return hashlib.sha256(data).hexdigest()

def sha512_hex(data):
    if type(data) is not bytes:
        raise ValueError("Expected bytes")
    return hashlib.sha512(data).hexdigest()

def verify_sha256(data,expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError("Invalid digest")
    return hmac.compare_digest(sha256_hex(data),expected)

def digest_chunks(chunks,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:
        raise ValueError("Invalid budget")
    digest=hashlib.sha256()
    size=0
    for chunk in chunks:
        if type(chunk) is not bytes:
            raise ValueError("Expected bytes")
        size+=len(chunk)
        if size>max_bytes:
            raise ValueError("Budget exceeded")
        digest.update(chunk)
    return digest.hexdigest()

def byte_summary(data):
    return {"bytes":len(data),"sha256":sha256_hex(data)}
