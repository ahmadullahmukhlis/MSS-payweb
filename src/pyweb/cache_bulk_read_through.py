from itertools import islice
class BulkCache:
    def __init__(self,cache): self.cache=cache
    def get_many(self,keys,loader,*,ttl=60):
        if isinstance(keys,str) or not callable(loader) or type(ttl) is not int or ttl<1: raise ValueError("Invalid bulk request")
        rows=list(islice(keys,1001))
        if len(rows)>1000 or any(not isinstance(k,str) or not 1<=len(k)<=512 for k in rows): raise ValueError("Invalid bulk keys")
        keys=tuple(dict.fromkeys(rows))
        if len(keys)>500: raise ValueError("Invalid bulk request")
        missing=object()
        values={k:self.cache.get(k,missing) for k in keys}
        absent=[k for k in keys if values[k] is missing]
        if absent:
            loaded=loader(tuple(absent))
            if not isinstance(loaded,dict) or set(loaded)!=set(absent): raise ValueError("Loader must return exactly missing keys")
            for key in absent:
                self.cache.put(key,loaded[key],ttl)
                values[key]=loaded[key]
        return values
