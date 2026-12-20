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


    def with_namespace(self,namespace):
        return VersionedCache(self.cache,namespace,self.version)

    def keys(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.key(key) for key in keys}

    def get_many(self,keys,default=None):
        """Read distinct logical keys using this version namespace."""
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:raise ValueError("Too many keys")
        prepared={key:self.key(key) for key in raw}
        return {key:self.cache.get(physical,default) for key,physical in prepared.items()}

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid batch")
        keys=self.keys(list(values))
        return {name:self.cache.put(key,values[name],ttl) for name,key in keys.items()}


    def contains(self,key):
        marker=object()
        return self.get(key,marker) is not marker

    def missing(self,keys):
        marker=object()
        return tuple(name for name,value in self.get_many(keys,marker).items() if value is marker)

    def get_previous(self,key,previous,default=None):
        marker=object()
        value=self.get(key,marker)
        return self.with_version(previous).get(key,default) if value is marker else value

    def promote_previous(self,key,previous,*,ttl=60):
        marker=object()
        value=self.get(key,marker)
        if value is not marker:return False
        value=self.with_version(previous).get(key,marker)
        if value is marker:return False
        self.put(key,value,ttl)
        return True
