from itertools import islice
class BulkCache:
    def __init__(self,cache): self.cache=cache
    def get_many(self,keys,loader,*,ttl=60):
        if isinstance(keys,(str,bytes)) or not callable(loader) or type(ttl) is not int or ttl<1: raise ValueError("Invalid bulk request")
        rows=list(islice(keys,1001))
        if len(rows)>1000 or any(not isinstance(k,str) or not 1<=len(k)<=512 for k in rows): raise ValueError("Invalid bulk keys")
        keys=tuple(dict.fromkeys(rows))
        if len(keys)>500: raise ValueError("Invalid bulk request")
        missing=object()
        values={k:self.cache.get(k,missing) for k in keys}
        absent=[k for k in keys if values[k] is missing]
        if absent:
            from .orm_tools import sync_call
            loaded=sync_call(loader,tuple(absent))
            if not isinstance(loaded,dict) or set(loaded)!=set(absent): raise ValueError("Loader must return exactly missing keys")
            for key in absent:
                self.cache.put(key,loaded[key],ttl)
                values[key]=loaded[key]
        return values

    def validate_keys(self,keys):
        from itertools import islice
        if isinstance(keys,(str,bytes)):raise ValueError("Expected keys")
        keys=tuple(islice(keys,501))
        if len(keys)>500 or any(not isinstance(k,str) or not 1<=len(k)<=512 for k in keys):raise ValueError("Invalid keys")
        return tuple(dict.fromkeys(keys))

    def cached_entries(self,keys):
        missing=object();result={}
        for k in self.validate_keys(keys):
            v=self.cache.get(k,missing)
            if v is not missing:result[k]=v
        return result

    def missing_keys(self,keys):
        keys=self.validate_keys(keys);hits=self.cached_entries(keys)
        return tuple(k for k in keys if k not in hits)

    def lookup_report(self,keys):
        keys=self.validate_keys(keys);hits=self.cached_entries(keys)
        return {"hits":hits,"missing":tuple(k for k in keys if k not in hits)}

    def load_checked(self,keys,loader,*,ttl=60):
        return self.get_many(self.validate_keys(keys),loader,ttl=ttl)

    def require_cached(self,keys):
        report=self.lookup_report(keys)
        if report["missing"]:raise LookupError("Cache entries unavailable")
        return report["hits"]

    def put_many(self,values,*,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or ttl<1:raise ValueError("Invalid cache write")
        for k in self.validate_keys(values):self.cache.put(k,values[k],ttl)
        return len(values)

    def forget_many(self,keys):
        return {k:self.cache.forget(k) for k in self.validate_keys(keys)}

    def refresh_many(self,keys,loader,*,ttl=60):
        keys=self.validate_keys(keys)
        if type(ttl) is not int or ttl<1:raise ValueError("Invalid TTL")
        from .orm_tools import sync_call
        values=sync_call(loader,keys)
        if not isinstance(values,dict) or set(values)!=set(keys):raise ValueError("Invalid loaded keys")
        self.put_many(values,ttl=ttl)
        return values

    def warm_report(self,keys,loader,*,ttl=60):
        keys=self.validate_keys(keys);values=self.load_checked(keys,loader,ttl=ttl)
        return {"keys":keys,"values":values,"count":len(values)}

    def has_all(self,keys):
        return not self.missing_keys(keys)

    def has_any(self,keys):
        return bool(self.cached_entries(keys))

    def cached_count(self,keys):
        return len(self.cached_entries(keys))

    def get_cached(self,key,default=None):
        self.validate_keys([key])
        return self.cache.get(key,default)

    def load_in_chunks(self,keys,loader,*,chunk_size=100,ttl=60):
        keys=self.validate_keys(keys)
        if type(chunk_size) is not int or chunk_size<1: raise ValueError('invalid chunk size')
        result={}
        for start in range(0,len(keys),chunk_size):
            result.update(self.get_many(keys[start:start+chunk_size],loader,ttl=ttl))
        return result

    def touch_many(self,keys,ttl=60):
        return {k:self.cache.touch(k,ttl) for k in self.validate_keys(keys)}

    def pull_many(self,keys,default=None):
        return {k:self.cache.pull(k,default) for k in self.validate_keys(keys)}

    def ttl_many(self,keys):
        return {k:self.cache.ttl(k) for k in self.validate_keys(keys)}

    def add_many(self,values,ttl=60):
        keys=self.validate_keys(list(values))
        return {k:self.cache.add(k,values[k],ttl) for k in keys}

    def replace_many(self,values,ttl=60):
        keys=self.validate_keys(list(values))
        return {k:self.cache.replace(k,values[k],ttl) for k in keys}
