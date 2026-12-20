import time
_MISSING=object()

class CachedLoader:
    def __init__(self,cache,leases,namespace="loader",*,clock=time.monotonic,pause=time.sleep):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=200 or not callable(clock) or not callable(pause):raise ValueError("Invalid loader configuration")
        self.cache,self.leases,self.namespace=cache,leases,namespace
        self.clock,self.pause=clock,pause
    def _now(self):
        value=self.clock()
        if type(value) not in (int,float) or not 0<=value<2**53:raise ValueError("Invalid monotonic clock")
        return value
    def get(self,key,load,*,ttl=60,lease=30,wait=2,max_attempts=1000):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or not callable(load) or type(ttl) is not int or not 1<=ttl<=2592000 or type(lease) is not int or not 1<=lease<=2592000 or type(wait) not in (int,float) or not 0<=wait<=30 or type(max_attempts) is not int or not 1<=max_attempts<=10000:raise ValueError("Invalid loader configuration")
        deadline=self._now()+wait
        lock=f"{self.namespace}:{key}"
        for attempt in range(max_attempts):
            value=self.cache.get(key,_MISSING)
            if value is not _MISSING:return value
            owner=self.leases.acquire(lock,lease)
            if owner:
                try:
                    value=self.cache.get(key,_MISSING)
                    if value is _MISSING:
                        value=load()
                        self.cache.put(key,value,ttl)
                    return value
                finally:self.leases.release(lock,owner)
            remaining=deadline-self._now()
            if remaining<=0 or attempt+1>=max_attempts:break
            self.pause(min(.05,remaining))
        raise TimeoutError("Cache regeneration busy")
