import hashlib,json,secrets

class TaggedCache:
    def __init__(self,cache,*,namespace="tags",generation_ttl=86400):
        if type(generation_ttl) is not int or generation_ttl<60:raise ValueError("Invalid generation lifetime")
        self.cache,self.namespace,self.ttl=cache,namespace,generation_ttl
    def _key(self,parts):
        return self.namespace+":"+hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).hexdigest()
    def _generation(self,tag):
        key=self._key(["tag",tag])
        value=self.cache.get(key)
        if value is None:
            value=secrets.token_hex(16)
            self.cache.put(key,value,self.ttl)
        return value
    def _entry(self,tags,key):
        tags=sorted(set(tags))
        if not tags or len(tags)>32:raise ValueError("Invalid tags")
        return self._key(["entry",key,[(t,self._generation(t)) for t in tags]])
    def put(self,tags,key,value,ttl=60):
        if not 1<=ttl<self.ttl:raise ValueError("Invalid entry TTL")
        self.cache.put(self._entry(tags,key),value,ttl)
    def get(self,tags,key,default=None):
        return self.cache.get(self._entry(tags,key),default)
    def invalidate(self,tag):
        self.cache.put(self._key(["tag",tag]),secrets.token_hex(16),self.ttl)
