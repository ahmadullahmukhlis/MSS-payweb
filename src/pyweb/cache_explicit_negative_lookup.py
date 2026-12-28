from collections.abc import Mapping
from itertools import islice

def _key(key):
    if not isinstance(key,str) or not 1<=len(key)<=512 or any(ord(c)<32 or ord(c)==127 for c in key):
        raise ValueError("Invalid cache key")
    return key

class NegativeLookup:
    def __init__(self,cache,*,hit_ttl=60,miss_ttl=10):
        if any(type(v) is not int or not 1<=v<=2**31-1 for v in (hit_ttl,miss_ttl)):raise ValueError("Invalid TTL")
        if any(not callable(getattr(cache,name,None)) for name in ("get","put","forget")):raise TypeError("Expected cache backend")
        self.cache,self.hit_ttl,self.miss_ttl=cache,hit_ttl,miss_ttl
    def lookup(self,key,loader,*,refresh=False,cache_misses=True):
        if not callable(loader) or type(refresh) is not bool or type(cache_misses) is not bool:raise ValueError("Invalid lookup policy")
        _key(key)
        if not refresh:
            cached=self.cache.get(key)
            if isinstance(cached,dict) and set(cached)=={"kind","value"} and cached.get("kind")=="negative-lookup-v1":
                if cached["value"] is not None or cache_misses:return cached["value"]
        from .orm_tools import sync_call
        value=sync_call(loader)
        if value is None and not cache_misses:self.cache.forget(key)
        else:self.cache.put(key,{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value
    def invalidate(self,key):return self.cache.forget(_key(key))

    def cached_state(self,key):
        row=self.cache.get(_key(key))
        if not isinstance(row,dict) or set(row)!={"kind","value"} or row.get("kind")!="negative-lookup-v1":return {"state":"absent"}
        return {"state":"negative" if row["value"] is None else "positive","value":row["value"]}

    def is_negative(self,key):
        return self.cached_state(key)["state"]=="negative"

    def is_positive(self,key):
        return self.cached_state(key)["state"]=="positive"

    def remember(self,key,value):
        self.cache.put(_key(key),{"kind":"negative-lookup-v1","value":value},self.miss_ttl if value is None else self.hit_ttl)
        return value

    def refresh(self,key,loader):
        _key(key)
        if not callable(loader):raise TypeError("Loader required")
        from .orm_tools import sync_call
        return self.remember(key,sync_call(loader))

    def require_positive(self,key):
        state=self.cached_state(key)
        if state["state"]!="positive":raise LookupError("No positive cached value")
        return state["value"]

    def lookup_many(self,keys,loader):
        if not callable(loader):raise ValueError("Invalid lookup")
        return {k:self.lookup(k,lambda k=k:loader(k)) for k in negative_key_inventory(keys)}

    def invalidate_many(self,keys):
        return {k:self.invalidate(k) for k in negative_key_inventory(keys)}

    def state_counts(self,keys):
        from collections import Counter
        return dict(Counter(self.cached_state(k)["state"] for k in negative_key_inventory(keys)))

    def with_ttls(self,*,hit_ttl,miss_ttl):
        return NegativeLookup(self.cache,hit_ttl=hit_ttl,miss_ttl=miss_ttl)

def negative_entry(value):
    return {"kind": "negative-lookup-v1", "value": value}


def negative_decode(entry):
    if isinstance(entry, dict) and set(entry) == {"kind", "value"} and entry["kind"] == "negative-lookup-v1":
        return ("negative" if entry["value"] is None else "positive", entry["value"])
    return "absent", None


def negative_key_inventory(keys, *, maximum=500):
    if isinstance(keys,(str,bytes,Mapping)) or type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid keys")
    try:rows=tuple(islice(iter(keys),maximum+1))
    except TypeError:raise ValueError("Invalid keys") from None
    if len(rows)>maximum:raise ValueError("Invalid keys")
    return tuple(dict.fromkeys(_key(key) for key in rows))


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
    if type(refresh) is not bool or not callable(loader):
        raise ValueError("Invalid batch policy")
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

def negative_validated_batch(lookup,keys,loader,*,validate,cache_misses=True,max_load=500):
    """Reload missing or rejected values; stage validation before publishing."""
    from .orm_tools import sync_call
    if not callable(loader) or not callable(validate) or type(cache_misses) is not bool or type(max_load) is not int or not 0<=max_load<=500:
        raise ValueError("Invalid batch policy")
    keys=negative_key_inventory(keys);result={};needed=[]
    for key in keys:
        state,value=negative_decode(lookup.cache.get(key))
        if state=="absent" or state=="negative" and not cache_misses or sync_call(validate,key,value) is not True:
            needed.append(key)
        else:result[key]=value
    if len(needed)>max_load:raise ValueError("Load budget exceeded")
    if needed:
        loaded=sync_call(loader,tuple(needed))
        if not isinstance(loaded,Mapping) or set(loaded)!=set(needed):raise ValueError("Invalid loader result")
        staged={k:loaded[k] for k in needed}
        if any(sync_call(validate,k,v) is not True for k,v in staged.items()):raise ValueError("Rejected cache value")
        for key,value in staged.items():
            if value is None and not cache_misses:lookup.invalidate(key)
            else:lookup.remember(key,value)
            result[key]=value
    return {key:result[key] for key in keys}

def negative_authorized_batch(lookup,keys,loader,*,actor,authorize,**options):
    from .orm_tools import sync_call
    keys=negative_key_inventory(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,key) is not True for key in keys):
        raise PermissionError("Cache lookup denied")
    return negative_validated_batch(lookup,keys,loader,**options)
