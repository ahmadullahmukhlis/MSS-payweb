import secrets

def verify_backend(cache):
    key="contract:"+secrets.token_hex(16)
    value={"probe":[1,True,None]}
    try:
        if cache.get(key,"absent")!="absent":raise RuntimeError("Unexpected existing key")
        cache.put(key,value,ttl=30)
        if cache.get(key)!=value:raise RuntimeError("Cache round trip failed")
        cache.forget(key)
        if cache.get(key,"absent")!="absent":raise RuntimeError("Cache invalidation failed")
        return True
    finally:cache.forget(key)
