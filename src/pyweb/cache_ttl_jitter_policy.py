import hashlib
def jittered_ttl(key,ttl,spread,*,namespace=None):
    if not isinstance(key,str) or not key or type(ttl) is not int or type(spread) is not int or not 0<=spread<ttl or ttl>31536000: raise ValueError("Invalid TTL policy")
    if namespace is not None:
        if not isinstance(namespace,str) or not namespace or len(namespace)>256:raise ValueError("Invalid namespace")
        import json
        key=json.dumps([namespace,key],ensure_ascii=True,separators=(",",":"))
    offset=int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],"big")%(2*spread+1)-spread
    return ttl+offset
