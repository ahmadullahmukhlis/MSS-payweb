import hashlib
import json

class VersionedCache:
    def __init__(self,cache,namespace,version):
        if not all(isinstance(v,str) and v for v in (namespace,version)): raise ValueError("Invalid namespace")
        self.cache,self.namespace,self.version=cache,namespace,version
    def key(self,key):
        if not isinstance(key,str) or not key: raise ValueError("Invalid key")
        return "versioned:"+hashlib.sha256(json.dumps([self.namespace,self.version,key],separators=(",",":")).encode()).hexdigest()
    def get(self,key,default=None): return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60): return self.cache.put(self.key(key),value,ttl)
    def forget(self,key): return self.cache.forget(self.key(key))
