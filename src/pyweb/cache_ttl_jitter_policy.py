import hashlib
def jittered_ttl(key,ttl,spread):
    if not isinstance(key,str) or not key or type(ttl) is not int or type(spread) is not int or not 0<=spread<ttl or ttl>31536000: raise ValueError("Invalid TTL policy")
    offset=int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],"big")%(2*spread+1)-spread
    return ttl+offset
