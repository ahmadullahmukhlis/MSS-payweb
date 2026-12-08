class NegativeLookup:
    def __init__(self,cache,*,hit_ttl=60,miss_ttl=10):
        if any(type(v) is not int or v<1 for v in (hit_ttl,miss_ttl)):raise ValueError("Invalid TTL")
        self.cache,self.hit_ttl,self.miss_ttl=cache,hit_ttl,miss_ttl
    def lookup(self,key,loader):
        cached=self.cache.get(key)
        if isinstance(cached,dict) and cached.get("kind")=="negative-lookup-v1" and "value" in cached:return cached["value"]
        value=loader()
        self.cache.put(key,{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value
    def invalidate(self,key):return self.cache.forget(key)
