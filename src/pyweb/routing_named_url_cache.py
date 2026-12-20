from functools import lru_cache
from threading import RLock

class NamedUrls:
    def __init__(self,app,*,max_entries=256):
        if type(max_entries) is not int or not 1<=max_entries<=4096:raise ValueError("Invalid cache capacity")
        self.app=app
        self._signature=None
        self._lock=RLock()
        self._cached=lru_cache(maxsize=max_entries)(self._resolve)
    def _resolve(self,name,params):
        return str(self.app.url_path_for(name,**dict(params)))
    def path(self,name,**params):
        return self.resolve(name,params)
    def resolve(self,name,params,*,cache=True):
        if not isinstance(name,str) or not 1<=len(name)<=200 or not isinstance(params,dict) or len(params)>64 or type(cache) is not bool or any(not isinstance(k,str) or not 1<=len(k)<=200 or type(v) not in (str,int) or (isinstance(v,str) and len(v)>4096) or (type(v) is int and not -(2**63)<=v<2**63) for k,v in params.items()):raise ValueError("Invalid route parameters")
        values=tuple(sorted(params.items()))
        with self._lock:
            signature=tuple((id(route),getattr(route,"name",None),getattr(route,"path",None)) for route in self.app.routes)
            if signature!=self._signature:
                self._cached.cache_clear()
                self._signature=signature
            return self._cached(name,values) if cache else self._resolve(name,values)
    def invalidate(self):
        with self._lock:self._cached.cache_clear()
    def stats(self):
        with self._lock:return self._cached.cache_info()
