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

    def cached_state(self,key):
        row=self.cache.get(key)
        if not isinstance(row,dict) or row.get("kind")!="negative-lookup-v1" or "value" not in row:return {"state":"absent"}
        return {"state":"negative" if row["value"] is None else "positive","value":row["value"]}

    def is_negative(self,key):
        return self.cached_state(key)["state"]=="negative"

    def is_positive(self,key):
        return self.cached_state(key)["state"]=="positive"

    def remember(self,key,value):
        self.cache.put(key,{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value

    def refresh(self,key,loader):
        if not callable(loader):raise TypeError("Loader required")
        return self.remember(key,loader())

    def require_positive(self,key):
        state=self.cached_state(key)
        if state["state"]!="positive":raise LookupError("No positive cached value")
        return state["value"]

    def lookup_many(self,keys,loader):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or not callable(loader):raise ValueError("Invalid lookup")
        return {k:self.lookup(k,lambda k=k:loader(k)) for k in dict.fromkeys(keys)}

    def invalidate_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid keys")
        return {k:self.invalidate(k) for k in dict.fromkeys(keys)}

    def state_counts(self,keys):
        from collections import Counter
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid keys")
        return dict(Counter(self.cached_state(k)["state"] for k in dict.fromkeys(keys)))

    def with_ttls(self,*,hit_ttl,miss_ttl):
        return NegativeLookup(self.cache,hit_ttl=hit_ttl,miss_ttl=miss_ttl)

