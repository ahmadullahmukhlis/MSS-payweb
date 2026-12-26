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
        from .orm_tools import sync_call
        value=sync_call(loader)
        if value is None and not cache_misses:self.cache.forget(key)
        else:self.cache.put(key,{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value
    def invalidate(self,key):return self.cache.forget(key)

    def cached_state(self,key):
        row=self.cache.get(key)
        if not isinstance(row,dict) or set(row)!={"kind","value"} or row.get("kind")!="negative-lookup-v1":return {"state":"absent"}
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
        from .orm_tools import sync_call
        return self.remember(key,sync_call(loader))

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

def negative_entry(value):
    return {"kind": "negative-lookup-v1", "value": value}


def negative_decode(entry):
    if isinstance(entry, dict) and set(entry) == {"kind", "value"} and entry["kind"] == "negative-lookup-v1":
        return ("negative" if entry["value"] is None else "positive", entry["value"])
    return "absent", None


def negative_key_inventory(keys, *, maximum=500):
    from itertools import islice
    if isinstance(keys, (str, bytes)) or type(maximum) is not int or not 1 <= maximum <= 1000:
        raise ValueError("invalid keys")
    rows = tuple(islice(keys, maximum + 1))
    if len(rows) > maximum or any(not isinstance(key, str) or not key for key in rows):
        raise ValueError("invalid keys")
    return tuple(dict.fromkeys(rows))


def negative_states(lookup, keys):
    return {key: negative_decode(lookup.cache.get(key))[0] for key in negative_key_inventory(keys)}


def negative_missing(lookup, keys):
    return tuple(key for key, state in negative_states(lookup, keys).items() if state == "absent")


def negative_lookup_checked(lookup, key, loader):
    from .orm_tools import sync_call
    negative_key_inventory([key])
    state, value = negative_decode(lookup.cache.get(key))
    return lookup.remember(key, sync_call(loader, key)) if state == "absent" else value


def negative_batch_load(lookup, keys, loader, *, refresh=False):
    from .orm_tools import sync_call
    from collections.abc import Mapping
    if type(refresh) is not bool:
        raise ValueError("invalid refresh")
    keys = negative_key_inventory(keys)
    result = {}
    missing = []
    for key in keys:
        state, value = negative_decode(lookup.cache.get(key))
        if refresh or state == "absent":
            missing.append(key)
        else:
            result[key] = value
    if missing:
        loaded = sync_call(loader, tuple(missing))
        if not isinstance(loaded, Mapping) or set(loaded) != set(missing):
            raise ValueError("loader must return every requested key and no extras")
        staged = [(key, loaded[key]) for key in missing]
        for key, value in staged:
            result[key] = lookup.remember(key, value)
    return {key: result[key] for key in keys}


def negative_refresh_batch(lookup, keys, loader):
    return negative_batch_load(lookup, keys, loader, refresh=True)


def negative_require_cached(lookup, keys):
    result = {}
    for key in negative_key_inventory(keys):
        state, value = negative_decode(lookup.cache.get(key))
        if state == "absent":
            raise KeyError(key)
        result[key] = value
    return result


def negative_report(lookup, keys):
    states = negative_states(lookup, keys)
    return {state: tuple(key for key, actual in states.items() if state == actual)
            for state in ("positive", "negative", "absent")}
