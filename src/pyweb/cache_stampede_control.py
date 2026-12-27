import time
import hashlib
from .orm_tools import sync_call
_MISSING=object()

class CachedLoader:
    def __init__(self,cache,leases,namespace="loader",*,clock=time.monotonic,pause=time.sleep):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=200 or not callable(clock) or not callable(pause):raise ValueError("Invalid loader configuration")
        if any(not callable(getattr(cache,n,None)) for n in ("get","put")) or any(not callable(getattr(leases,n,None)) for n in ("acquire","release")):raise TypeError("Invalid cache or lease backend")
        if any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid namespace")
        self.cache,self.leases,self.namespace=cache,leases,namespace
        self.clock,self.pause=clock,pause
    def lock_key(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or any(ord(c)<32 or ord(c)==127 for c in key):raise ValueError("Invalid cache key")
        prefix=self.namespace.encode("utf-8")
        return "loader:"+hashlib.sha256(len(prefix).to_bytes(4,"big")+prefix+key.encode("utf-8")).hexdigest()
    def _now(self):
        value=sync_call(self.clock)
        if type(value) not in (int,float) or not 0<=value<2**53:raise ValueError("Invalid monotonic clock")
        return value
    def get(self,key,load,*,ttl=60,lease=30,wait=2,max_attempts=1000):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or not callable(load) or type(ttl) is not int or not 1<=ttl<=2592000 or type(lease) is not int or not 1<=lease<=2592000 or type(wait) not in (int,float) or not 0<=wait<=30 or type(max_attempts) is not int or not 1<=max_attempts<=10000:raise ValueError("Invalid loader configuration")
        if any(ord(c)<32 or ord(c)==127 for c in key):raise ValueError("Invalid cache key")
        deadline=self._now()+wait
        lock=self.lock_key(key)
        for attempt in range(max_attempts):
            value=self.cache.get(key,_MISSING)
            if value is not _MISSING:return value
            owner=self.leases.acquire(lock,lease)
            if owner:
                try:
                    value=self.cache.get(key,_MISSING)
                    if value is _MISSING:
                        value=sync_call(load)
                        self.cache.put(key,value,ttl)
                    return value
                finally:self.leases.release(lock,owner)
            remaining=deadline-self._now()
            if remaining<=0 or attempt+1>=max_attempts:break
            sync_call(self.pause,min(.05,remaining))
        raise TimeoutError("Cache regeneration busy")

def validate_key(key):
    if not isinstance(key,str) or not 1<=len(key)<=250 or any(ord(c)<32 or ord(c)==127 for c in key):raise ValueError("Invalid cache key")
    return key

def validate_options(ttl,lease,wait):
    import math
    if type(ttl) is not int or not 1<=ttl<=2592000 or type(lease) is not int or not 1<=lease<=3600 or type(wait) not in (int,float) or not math.isfinite(wait) or not 0<=wait<=30:raise ValueError("Invalid loader options")
    return {"ttl":ttl,"lease":lease,"wait":wait}

def load_checked(loader,key,callback,*,ttl=60,lease=30,wait=2):
    if not callable(callback):raise TypeError("Loader required")
    return loader.get(validate_key(key),callback,**validate_options(ttl,lease,wait))

def load_authorized(loader,key,callback,*,actor,authorize,**options):
    validate_key(key)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,key) is not True:raise PermissionError("Cache denied")
    return load_checked(loader,key,callback,**options)

def prepare_loads(entries):
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100:raise ValueError("Invalid load batch")
    rows=tuple((validate_key(k),f) for k,f in entries)
    if len({k for k,f in rows})!=len(rows) or any(not callable(f) for k,f in rows):raise ValueError("Invalid load entries")
    return rows

def warm_many(loader,entries,*,ttl=60,lease=30,wait=2):
    options=validate_options(ttl,lease,wait)
    return {k:load_checked(loader,k,f,**options) for k,f in prepare_loads(entries)}

def warm_authorized(loader,entries,*,actor,authorize,**options):
    rows=prepare_loads(entries)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k,f in rows):raise PermissionError("Cache denied")
    return warm_many(loader,rows,**options)

def warm_report(loader,entries,**options):
    rows=prepare_loads(entries);options=validate_options(**{**{'ttl':60,'lease':30,'wait':2},**options});completed=[];busy=[]
    for k,f in rows:
        try:load_checked(loader,k,f,**options)
        except TimeoutError:busy.append(k)
        else:completed.append(k)
    return {"completed":tuple(completed),"timeouts":tuple(busy)}

def require_warmed(report):
    if report["timeouts"]:raise RuntimeError("Cache warming incomplete")
    return report

def loader_scope(loader,namespace):
    validate_key(namespace)
    return CachedLoader(loader.cache,loader.leases,namespace=namespace,clock=loader.clock,pause=loader.pause)
