class BulkCache:
    def __init__(self,cache):self.cache=cache
    def get_many(self,keys,loader,*,ttl=60):
        keys=tuple(dict.fromkeys(keys))
        if len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or type(ttl) is not int or ttl<1:raise ValueError("Invalid bulk request")
        missing=object()
        values={k:self.cache.get(k,missing) for k in keys}
        absent=[k for k in keys if values[k] is missing]
        if absent:
            loaded=loader(tuple(absent))
            if not isinstance(loaded,dict) or set(loaded)!=set(absent):raise ValueError("Loader must return exactly missing keys")
            for key in absent:
                self.cache.put(key,loaded[key],ttl)
                values[key]=loaded[key]
        return values
