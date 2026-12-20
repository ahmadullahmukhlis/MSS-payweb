import secrets
class JitteredCache:
    def __init__(self,cache,*,spread=10,randbelow=secrets.randbelow):
        if type(spread) is not int or not 0<=spread<=3600 or not callable(randbelow): raise ValueError("Invalid jitter policy")
        self.cache,self.spread,self.randbelow=cache,spread,randbelow
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1: raise ValueError("Invalid TTL")
        limit=min(self.spread,ttl-1)+1
        jitter=self.randbelow(limit)
        if type(jitter) is not int or not 0<=jitter<limit: raise ValueError("Invalid random jitter")
        return self.cache.put(key,value,ttl-jitter)
    def get(self,key,default=None): return self.cache.get(key,default)
    def forget(self,key): return self.cache.forget(key)
