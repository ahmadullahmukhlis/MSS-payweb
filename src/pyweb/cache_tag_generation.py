import hashlib,json,secrets
from itertools import islice

def _name(value):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid cache name")
    return value

class TaggedCache:
    def __init__(self,cache,*,namespace="tags",generation_ttl=86400):
        if type(generation_ttl) is not int or not 60<=generation_ttl<=2592000:raise ValueError("Invalid generation lifetime")
        self.cache,self.namespace,self.ttl=cache,_name(namespace),generation_ttl
    def _key(self,parts):
        return self.namespace+":"+hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).hexdigest()
    def _generation(self,tag):
        key=self._key(["tag",tag])
        value=self.cache.get(key)
        if value is None:
            value=secrets.token_hex(16)
            self.cache.put(key,value,self.ttl)
        return value
    def _tags(self,tags):
        if isinstance(tags,(str,bytes)):raise ValueError("Invalid tags")
        raw=tuple(islice(tags,33))
        if not 1<=len(raw)<=32:raise ValueError("Invalid tags")
        return sorted(set(_name(t) for t in raw))
    def _entry(self,tags,key):
        key=_name(key)
        tags=self._tags(tags)
        return self._key(["entry",key,[(t,self._generation(t)) for t in tags]])
    def put(self,tags,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<self.ttl:raise ValueError("Invalid entry TTL")
        self.cache.put(self._entry(tags,key),value,ttl)
    def get(self,tags,key,default=None):return self.cache.get(self._entry(tags,key),default)
    def invalidate(self,tag):self.cache.put(self._key(["tag",_name(tag)]),secrets.token_hex(16),self.ttl)
    def invalidate_many(self,tags):
        names=self._tags(tags)
        for tag in names:self.invalidate(tag)
        return len(names)
