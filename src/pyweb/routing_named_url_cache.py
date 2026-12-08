from functools import lru_cache

class NamedUrls:
    def __init__(self,app,*,max_entries=256):
        if type(max_entries) is not int or not 1<=max_entries<=4096:raise ValueError("Invalid cache capacity")
        self.app=app
        self._signature=None
        self._cached=lru_cache(maxsize=max_entries)(self._resolve)
    def _resolve(self,name,params):
        return str(self.app.url_path_for(name,**dict(params)))
    def path(self,name,**params):
        if not isinstance(name,str) or not name or any(type(v) not in (str,int) for v in params.values()):raise ValueError("Invalid route parameters")
        signature=tuple((id(route),getattr(route,"name",None),getattr(route,"path",None)) for route in self.app.routes)
        if signature!=self._signature:
            self._cached.cache_clear()
            self._signature=signature
        return self._cached(name,tuple(sorted(params.items())))
    def invalidate(self):
        self._cached.cache_clear()
    def stats(self):
        return self._cached.cache_info()
