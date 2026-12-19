class NegativeLookup:
    def __init__(self,cache,*,hit_ttl=60,miss_ttl=10):
        if any(type(v) is not int or not 1<=v<=2**31-1 for v in (hit_ttl,miss_ttl)):raise ValueError("Invalid TTL")
        self.cache,self.hit_ttl,self.miss_ttl=cache,hit_ttl,miss_ttl
    def lookup(self,key,loader,*,refresh=False,cache_misses=True):
        if not callable(loader) or type(refresh) is not bool or type(cache_misses) is not bool:raise ValueError("Invalid lookup policy")
        if not refresh:
            cached=self.cache.get(key)
            if isinstance(cached,dict) and set(cached)=={"kind","value"} and cached.get("kind")=="negative-lookup-v1":
                if cached["value"] is not None or cache_misses:return cached["value"]
        value=loader()
        if value is None and not cache_misses:self.cache.forget(key)
        else:self.cache.put(key,{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value
    def invalidate(self,key):return self.cache.forget(key)
