import re
class Namespace:
    """Restrict cache operations to one explicitly selected key prefix."""
    def __init__(self,cache,prefix):
        if not isinstance(prefix,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",prefix):
            raise ValueError("Invalid namespace")
        if not all(callable(getattr(cache,name,None)) for name in ("get","put","forget","has")):
            raise TypeError("Cache adapter required")
        self._cache,self._prefix=cache,prefix
    def _key(self,key):
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",key):
            raise ValueError("Invalid cache key")
        return self._prefix+":"+key
    def get(self,key,default=None):return self._cache.get(self._key(key),default)
    def put(self,key,value,ttl=60):return self._cache.put(self._key(key),value,ttl)
    def has(self,key):return self._cache.has(self._key(key))
    def forget(self,key):return self._cache.forget(self._key(key))
