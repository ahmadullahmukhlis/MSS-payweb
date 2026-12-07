import time

_MISSING=object()

class CachedLoader:
    def __init__(self, cache, leases, namespace="loader"):
        self.cache,self.leases,self.namespace=cache,leases,namespace
    def get(self,key,load,*,ttl=60,lease=30,wait=2):
        if not key or not callable(load) or ttl<1 or lease<1 or not 0<=wait<=30:
            raise ValueError("Invalid loader configuration")
        deadline=time.monotonic()+wait
        while True:
            value=self.cache.get(key,_MISSING)
            if value is not _MISSING: return value
            lock=f"{self.namespace}:{key}"
            owner=self.leases.acquire(lock,lease)
            if owner:
                try:
                    value=self.cache.get(key,_MISSING)
                    if value is _MISSING:
                        value=load()
                        self.cache.put(key,value,ttl)
                    return value
                finally:
                    self.leases.release(lock,owner)
            if time.monotonic()>=deadline: raise TimeoutError("Cache regeneration busy")
            time.sleep(min(.05,max(0,deadline-time.monotonic())))
