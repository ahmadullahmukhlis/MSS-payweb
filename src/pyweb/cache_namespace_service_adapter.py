import hashlib
class NamespacedCache:
    def __init__(self,cache,namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid namespace")
        self.cache=cache
        self.prefix="ns:"+hashlib.sha256(namespace.encode()).hexdigest()+":"
    def key(self,key):
        if not isinstance(key,str) or not key or len(key)>1024:raise ValueError("Invalid key")
        return self.prefix+hashlib.sha256(key.encode()).hexdigest()
    def child(self,namespace):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid child namespace")
        result=NamespacedCache(self.cache,namespace)
        result.prefix="ns:"+hashlib.sha256((self.prefix+namespace).encode()).hexdigest()+":"
        return result
    def get(self,key,default=None):return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        return self.cache.put(self.key(key),value,ttl)
    def forget(self,key):return self.cache.forget(self.key(key))

    def keys(self,keys):
        from itertools import islice
        if isinstance(keys,str): raise ValueError("Expected key collection")
        names=tuple(islice(keys,501))
        if len(names)>500: raise ValueError("Too many keys")
        return {k:self.key(k) for k in names}

    def contains(self,key):
        absent=object()
        return self.get(key,absent) is not absent

    def get_many(self,keys,default=None):
        return {k:self.get(k,default) for k in self.keys(keys)}

    def cached_many(self,keys):
        absent=object()
        result={}
        for key in self.keys(keys):
            value=self.get(key,absent)
            if value is not absent: result[key]=value
        return result

    def put_many(self,values,*,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or ttl<1: raise ValueError("Invalid write")
        keys=self.keys(values)
        return {k:self.cache.put(v,values[k],ttl) for k,v in keys.items()}

    def forget_many(self,keys):
        return {k:self.cache.forget(v) for k,v in self.keys(keys).items()}

    def require(self,key):
        absent=object()
        value=self.get(key,absent)
        if value is absent: raise LookupError("Cache entry missing")
        return value

    def remember(self,key,loader,*,ttl=60):
        if not callable(loader) or type(ttl) is not int or ttl<1: raise ValueError("Invalid cache loader")
        absent=object();value=self.get(key,absent)
        if value is absent:
            value=loader();self.put(key,value,ttl)
        return value

    def with_namespace(self,namespace):
        return NamespacedCache(self.cache,namespace)

    def lookup_report(self,keys):
        names=self.keys(keys);hits=self.cached_many(names)
        return {"hits":hits,"missing":tuple(k for k in names if k not in hits)}

