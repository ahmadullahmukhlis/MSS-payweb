import secrets

class JitteredCache:
    def __init__(self,cache,*,spread=10,randbelow=secrets.randbelow):
        if type(spread) is not int or not 0<=spread<=3600:raise ValueError("Invalid spread")
        self.cache,self.spread,self.randbelow=cache,spread,randbelow
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or ttl<1:raise ValueError("Invalid TTL")
        jitter=self.randbelow(min(self.spread,ttl-1)+1)
        return self.cache.put(key,value,ttl-jitter)
    def get(self,key,default=None):return self.cache.get(key,default)
    def forget(self,key):return self.cache.forget(key)
