import time

_MISSING=object()

class CachedLoader:
    def __init__(self, cache, leases, namespace="loader"):
        self.cache,self.leases,self.namespace=cache,leases,namespace
    def get(self,key,load,*,ttl=60,lease=30,wait=2):
        if not key or not callable(load) or ttl<1 or lease<1 or not 0<=wait<=30:
            raise ValueError("Invalid loader configuration")
        deadline=time.monotonic()+wait
        while True:
            value=self.cache.get(key,_MISSING)
            if value is not _MISSING: return value
            lock=f"{self.namespace}:{key}"
            owner=self.leases.acquire(lock,lease)
            if owner:
                try:
                    value=self.cache.get(key,_MISSING)
                    if value is _MISSING:
                        value=load()
                        self.cache.put(key,value,ttl)
                    return value
                finally:
                    self.leases.release(lock,owner)
            if time.monotonic()>=deadline: raise TimeoutError("Cache regeneration busy")
            time.sleep(min(.05,max(0,deadline-time.monotonic())))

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
    if actor is None or not callable(authorize) or authorize(actor,key) is not True:raise PermissionError("Cache denied")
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
    if actor is None or not callable(authorize) or any(authorize(actor,k) is not True for k,f in rows):raise PermissionError("Cache denied")
    return warm_many(loader,rows,**options)

def warm_report(loader,entries,**options):
    rows=prepare_loads(entries);completed=[];busy=[]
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
    return CachedLoader(loader.cache,loader.leases,namespace=namespace)
