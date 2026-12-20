import hashlib
import json
from itertools import islice

def _part(value):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid cache key component")
    return value

class VersionedCache:
    def __init__(self,cache,namespace,version):
        self.cache,self.namespace,self.version=cache,_part(namespace),_part(version)
    def key(self,key):
        return "versioned:"+hashlib.sha256(json.dumps([self.namespace,self.version,_part(key)],separators=(",",":")).encode()).hexdigest()
    def get(self,key,default=None):return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60):return self.cache.put(self.key(key),value,ttl)
    def forget(self,key):return self.cache.forget(self.key(key))
    def with_version(self,version):return VersionedCache(self.cache,self.namespace,version)
    def forget_many(self,keys):
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:raise ValueError("Too many keys")
        prepared=[self.key(k) for k in raw]
        for key in dict.fromkeys(prepared):self.cache.forget(key)
        return len(set(prepared))

    def get_many(self,keys,default=None):
        """Read distinct logical keys using this version namespace."""
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:raise ValueError("Too many keys")
        prepared={key:self.key(key) for key in raw}
        return {key:self.cache.get(physical,default) for key,physical in prepared.items()}
