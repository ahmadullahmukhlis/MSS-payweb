from itertools import islice
from collections.abc import Mapping

def _key_inventory(keys):
    if isinstance(keys,(str,bytes,Mapping)):raise ValueError("Expected key inventory")
    try:rows=tuple(islice(iter(keys),501))
    except TypeError:raise ValueError("Expected key inventory") from None
    if len(rows)>500 or any(not isinstance(k,str) or not 1<=len(k)<=512 or any(ord(c)<32 or ord(c)==127 for c in k) for k in rows):
        raise ValueError("Invalid cache keys")
    return tuple(dict.fromkeys(rows))

class BulkCache:
    def __init__(self,cache):
        if any(not callable(getattr(cache,n,None)) for n in ("get","put")):raise TypeError("Expected cache backend")
        self.cache=cache
    def get_many(self,keys,loader,*,ttl=60):
        if not callable(loader):raise ValueError('Invalid loader')
        self._ttl(ttl)
        keys=self.validate_keys(keys)
        missing=object()
        values={k:self.cache.get(k,missing) for k in keys}
        absent=[k for k in keys if values[k] is missing]
        if absent:
            from .orm_tools import sync_call
            loaded=sync_call(loader,tuple(absent))
            if not isinstance(loaded,dict) or set(loaded)!=set(absent): raise ValueError("Loader must return exactly missing keys")
            loaded={key:loaded[key] for key in absent}
            for key in absent:
                self.cache.put(key,loaded[key],ttl)
                values[key]=loaded[key]
        return values

    @staticmethod
    def _ttl(ttl):
        if type(ttl) is not int or not 1<=ttl<=2592000:raise ValueError("Invalid TTL")
        return ttl

    def validate_keys(self,keys):
        return _key_inventory(keys)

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
        if not isinstance(values,dict):raise ValueError("Invalid cache write")
        self._ttl(ttl)
        keys=self.validate_keys(values.keys())
        snapshot={k:values[k] for k in keys}
        for k in keys:self.cache.put(k,snapshot[k],ttl)
        return len(snapshot)

    def forget_many(self,keys):
        return {k:self.cache.forget(k) for k in self.validate_keys(keys)}

    def refresh_many(self,keys,loader,*,ttl=60):
        keys=self.validate_keys(keys)
        self._ttl(ttl)
        if not callable(loader):raise TypeError("Expected loader")
        if not keys:return {}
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
        if type(chunk_size) is not int or not 1<=chunk_size<=500: raise ValueError('invalid chunk size')
        self._ttl(ttl)
        if not callable(loader):raise TypeError('Expected loader')
        result={}
        for start in range(0,len(keys),chunk_size):
            result.update(self.get_many(keys[start:start+chunk_size],loader,ttl=ttl))
        return result

    def touch_many(self,keys,ttl=60):
        self._ttl(ttl)
        return {k:self.cache.touch(k,ttl) for k in self.validate_keys(keys)}

    def pull_many(self,keys,default=None):
        return {k:self.cache.pull(k,default) for k in self.validate_keys(keys)}

    def ttl_many(self,keys):
        return {k:self.cache.ttl(k) for k in self.validate_keys(keys)}

    def add_many(self,values,ttl=60):
        self._ttl(ttl)
        if not isinstance(values,dict):raise ValueError('Expected mapping')
        keys=self.validate_keys(list(values))
        return {k:self.cache.add(k,values[k],ttl) for k in keys}

    def replace_many(self,values,ttl=60):
        self._ttl(ttl)
        if not isinstance(values,dict):raise ValueError('Expected mapping')
        keys=self.validate_keys(list(values))
        return {k:self.cache.replace(k,values[k],ttl=ttl) for k in keys}

def bulk_ttl_policy(ttl):
    if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid TTL")
    return ttl

def bulk_validate_values(values,keys,validate):
    from .orm_tools import sync_call
    if not callable(validate) or not isinstance(values,dict) or set(values)!=set(keys):raise ValueError("Invalid cache values")
    values={k:values[k] for k in keys}
    if any(sync_call(validate,k,values[k]) is not True for k in keys):raise ValueError("Cache value rejected")
    return values

def bulk_scoped_keys(bulk,namespace,keys):
    import hashlib,json
    if not isinstance(namespace,str) or not 1<=len(namespace)<=128:raise ValueError("Invalid namespace")
    return {k:"bulk:"+hashlib.sha256(json.dumps([namespace,k],separators=(",",":")).encode()).hexdigest() for k in bulk.validate_keys(keys)}

def bulk_scoped_read(bulk,namespace,keys,loader,*,validate,ttl=60):
    from .orm_tools import sync_call
    ttl=bulk_ttl_policy(ttl);mapping=bulk_scoped_keys(bulk,namespace,keys)
    reverse={v:k for k,v in mapping.items()}
    def load(missing):
        originals=tuple(reverse[k] for k in missing)
        values=bulk_validate_values(sync_call(loader,originals),originals,validate)
        return {mapping[k]:v for k,v in values.items()}
    results=bulk.get_many(mapping.values(),load,ttl=ttl)
    values={k:results[v] for k,v in mapping.items()}
    return bulk_validate_values(values,tuple(mapping),validate)

def bulk_authorized_read(bulk,namespace,keys,loader,*,actor,authorize,validate,ttl=60):
    from .orm_tools import sync_call
    keys=bulk.validate_keys(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys):raise PermissionError("Cache read denied")
    return bulk_scoped_read(bulk,namespace,keys,loader,validate=validate,ttl=ttl)

def bulk_scoped_forget(bulk,namespace,keys):
    mapping=bulk_scoped_keys(bulk,namespace,keys)
    return {k:bulk.cache.forget(v) for k,v in mapping.items()}

def bulk_selective_refresh(bulk,keys,loader,predicate,*,validate,ttl=60):
    from .orm_tools import sync_call
    ttl=bulk_ttl_policy(ttl);keys=bulk.validate_keys(keys)
    if not all(callable(fn) for fn in (loader,predicate,validate)):raise TypeError("Expected callbacks")
    hits=bulk.cached_entries(keys)
    selected=[]
    for k in keys:
        if k not in hits or sync_call(validate,k,hits[k]) is not True:
            selected.append(k);continue
        decision=sync_call(predicate,k,hits[k])
        if type(decision) is not bool:raise TypeError("Expected boolean refresh decision")
        if decision:selected.append(k)
    if selected:
        selected=tuple(selected)
        values=bulk_validate_values(sync_call(loader,selected),selected,validate)
        bulk.put_many(values,ttl=ttl);hits.update(values)
    return {k:hits[k] for k in keys}

def bulk_refresh_report(bulk,keys,loader,*,validate,ttl=60):
    from .orm_tools import sync_call
    ttl=bulk_ttl_policy(ttl);keys=bulk.validate_keys(keys)
    values=bulk_validate_values(sync_call(loader,keys),keys,validate)
    bulk.put_many(values,ttl=ttl)
    return {"count":len(keys),"keys":keys}

def bulk_invalid_keys(bulk,keys,validate):
    from .orm_tools import sync_call
    return tuple(k for k,v in bulk.cached_entries(keys).items() if sync_call(validate,k,v) is not True)

def bulk_purge_invalid(bulk,keys,validate):
    return bulk.forget_many(bulk_invalid_keys(bulk,keys,validate))

def bulk_load_plan(bulk,keys,validate):
    from .orm_tools import sync_call
    if not callable(validate): raise TypeError('Expected validator')
    keys=bulk.validate_keys(keys);hits=bulk.cached_entries(keys);good={k:v for k,v in hits.items() if sync_call(validate,k,v) is True}
    return {'keys':keys,'hits':good,'missing':tuple(k for k in keys if k not in hits),'invalid':tuple(k for k in keys if k in hits and k not in good)}

def bulk_load_validated(bulk,keys,loader,*,validate,ttl=60):
    from .orm_tools import sync_call
    bulk_ttl_policy(ttl);plan=bulk_load_plan(bulk,keys,validate);needed=(*plan['missing'],*plan['invalid']);values=dict(plan['hits'])
    if needed:
        loaded=bulk_validate_values(sync_call(loader,needed),needed,validate);bulk.put_many(loaded,ttl=ttl);values.update(loaded)
    return {k:values[k] for k in plan['keys']}

def bulk_load_authorized(bulk,keys,loader,*,actor,authorize,validate,ttl=60):
    from .orm_tools import sync_call
    keys=bulk.validate_keys(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys): raise PermissionError('Cache denied')
    return bulk_load_validated(bulk,keys,loader,validate=validate,ttl=ttl)

def bulk_require_valid_hits(bulk,keys,validate):
    plan=bulk_load_plan(bulk,keys,validate)
    if plan['missing'] or plan['invalid']: raise LookupError('Valid cache entries unavailable')
    return plan['hits']

def bulk_plan_counts(plan):
    if not isinstance(plan,dict) or set(plan)!={'keys','hits','missing','invalid'}: raise ValueError('Invalid load plan')
    return {'requested':len(plan['keys']),'hits':len(plan['hits']),'missing':len(plan['missing']),'invalid':len(plan['invalid'])}

def bulk_validate_budget(bulk,keys,validate,*,max_load):
    if type(max_load) is not int or not 0<=max_load<=500: raise ValueError('Invalid load budget')
    plan=bulk_load_plan(bulk,keys,validate)
    if len(plan['missing'])+len(plan['invalid'])>max_load: raise ValueError('Load budget exceeded')
    return plan

def bulk_load_budgeted(bulk,keys,loader,*,validate,max_load,ttl=60):
    from .orm_tools import sync_call
    bulk_ttl_policy(ttl);plan=bulk_validate_budget(bulk,keys,validate,max_load=max_load);needed=(*plan['missing'],*plan['invalid']);values=dict(plan['hits'])
    if needed:
        loaded=bulk_validate_values(sync_call(loader,needed),needed,validate);bulk.put_many(loaded,ttl=ttl);values.update(loaded)
    return {k:values[k] for k in plan['keys']}

def bulk_refresh_validated(bulk,keys,loader,*,validate,ttl=60):
    from .orm_tools import sync_call
    keys=bulk.validate_keys(keys);bulk_ttl_policy(ttl);values=bulk_validate_values(sync_call(loader,keys),keys,validate)
    return bulk.put_many(values,ttl=ttl)

def bulk_validate_existing(bulk,keys,validate):
    plan=bulk_load_plan(bulk,keys,validate)
    return {'valid':tuple(plan['hits']),'invalid':plan['invalid'],'missing':plan['missing']}

def bulk_load_plan_report(bulk,keys,validate):
    plan=bulk_load_plan(bulk,keys,validate)
    return {**bulk_plan_counts(plan),'load_keys':(*plan['missing'],*plan['invalid'])}


def async_bulk_keys(bulk,keys):
    return bulk.validate_keys(keys)

def async_bulk_ttl(ttl):
    return bulk_ttl_policy(ttl)

def async_bulk_lookup(bulk,keys):
    return bulk.lookup_report(keys)

async def async_bulk_call(loader,keys):
    import inspect,asyncio
    if not callable(loader):raise TypeError("Expected loader")
    if inspect.iscoroutinefunction(loader):return await loader(keys)
    result=await asyncio.to_thread(loader,keys)
    return await result if inspect.isawaitable(result) else result

async def async_bulk_validate(values,keys,validate):
    if not callable(validate):raise TypeError("Expected validator")
    if not isinstance(values,dict) or set(values)!=set(keys):raise ValueError("Invalid loaded keys")
    values={k:values[k] for k in keys}
    for k in keys:
        if await async_bulk_call(lambda pair:validate(*pair),(k,values[k])) is not True:raise ValueError("Invalid loaded value")
    return values

async def async_bulk_load(bulk,keys,loader,*,validate,ttl=60):
    ttl=bulk_ttl_policy(ttl)
    report=bulk.lookup_report(keys);hits=report["hits"];missing=report["missing"]
    await async_bulk_validate(hits,tuple(hits),validate)
    if missing:
        values=await async_bulk_validate(await async_bulk_call(loader,missing),missing,validate)
        bulk.put_many(values,ttl=ttl);hits.update(values)
    return hits

async def async_bulk_refresh(bulk,keys,loader,*,validate,ttl=60):
    keys=bulk.validate_keys(keys);ttl=bulk_ttl_policy(ttl)
    values=await async_bulk_validate(await async_bulk_call(loader,keys),keys,validate)
    bulk.put_many(values,ttl=ttl)
    return values

async def async_bulk_authorized(bulk,keys,loader,*,actor,authorize,validate,ttl=60):
    keys=bulk.validate_keys(keys)
    if actor is None or not callable(authorize):raise PermissionError("Cache denied")
    for key in keys:
        if await async_bulk_call(lambda k:authorize(actor,k),key) is not True:raise PermissionError("Cache denied")
    return await async_bulk_load(bulk,keys,loader,validate=validate,ttl=ttl)

async def async_bulk_timeout(bulk,keys,loader,*,seconds,validate,ttl=60):
    import asyncio,math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0:raise ValueError("Invalid timeout")
    async with asyncio.timeout(seconds):return await async_bulk_load(bulk,keys,loader,validate=validate,ttl=ttl)

async def async_bulk_report(bulk,keys,loader,*,validate,ttl=60):
    keys=bulk.validate_keys(keys);values=await async_bulk_load(bulk,keys,loader,validate=validate,ttl=ttl)
    return {"count":len(values),"keys":keys}


class AsyncBulkCache:
    """Read-through for native async backends with get_many and put_many.

    Backend batch writes must provide their own consistency guarantees.
    Concurrent callers may independently load the same misses.
    """
    def __init__(self,backend):
        if any(not callable(getattr(backend,name,None)) for name in ("get_many","put_many")):
            raise TypeError("Expected asynchronous bulk backend")
        self.backend=backend

    @staticmethod
    def keys(keys):
        return _key_inventory(keys)

    async def _backend_call(self,name,*args,**kwargs):
        from inspect import isawaitable
        pending=getattr(self.backend,name)(*args,**kwargs)
        if not isawaitable(pending):
            raise TypeError("Expected asynchronous cache backend")
        return await pending

    async def lookup(self,keys):
        keys=self.keys(keys)
        if not keys:
            return {}
        result=await self._backend_call("get_many",keys)
        if not isinstance(result,dict) or not result.keys()<=set(keys):
            raise ValueError("Unexpected cache entries")
        return {key:result[key] for key in keys if key in result}

    async def get_many(self,keys,loader,*,validate,ttl=60,max_load=500,
                       actor=None,authorize=None,refresh=False):
        keys=self.keys(keys)
        ttl=bulk_ttl_policy(ttl)
        if (not callable(loader) or not callable(validate) or type(max_load) is not int
                or not 0<=max_load<=500 or type(refresh) is not bool):
            raise ValueError("Invalid load policy")
        if authorize is not None:
            if actor is None or not callable(authorize):
                raise PermissionError("Cache denied")
            for key in keys:
                if await async_bulk_call(lambda k:authorize(actor,k),key) is not True:
                    raise PermissionError("Cache denied")
        if not keys:
            return {}
        hits={} if refresh else await self.lookup(keys)
        good={}
        for key,value in hits.items():
            decision=await async_bulk_call(lambda pair:validate(*pair),(key,value))
            if type(decision) is not bool:
                raise TypeError("Expected boolean validation")
            if decision:
                good[key]=value
        needed=tuple(key for key in keys if key not in good)
        if len(needed)>max_load:
            raise ValueError("Load budget exceeded")
        if needed:
            loaded=await async_bulk_call(loader,needed)
            if not isinstance(loaded,dict) or set(loaded)!=set(needed):
                raise ValueError("Loader must return exactly missing keys")
            loaded=dict(loaded)
            loaded=await async_bulk_validate(loaded,needed,validate)
            await self._backend_call("put_many",loaded,ttl=ttl)
            good.update(loaded)
        return {key:good[key] for key in keys}

    async def require_cached(self,keys):
        keys=self.keys(keys)
        result=await self.lookup(keys)
        if len(result)!=len(keys):
            raise LookupError("Cache entries unavailable")
        return result

    async def get_with_timeout(self,keys,loader,*,seconds,**options):
        import asyncio,math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=3600:
            raise ValueError("Invalid timeout")
        async with asyncio.timeout(seconds):
            return await self.get_many(keys,loader,**options)


    async def inspect(self,keys,*,validate,actor=None,authorize=None):
        """Classify a bounded inventory without loading or modifying entries."""
        keys=self.keys(keys)
        if not callable(validate):raise TypeError("Expected validator")
        if authorize is not None:
            if actor is None or not callable(authorize):raise PermissionError("Cache denied")
            for key in keys:
                if await async_bulk_call(lambda k:authorize(actor,k),key) is not True:
                    raise PermissionError("Cache denied")
        hits=await self.lookup(keys)
        valid={}
        invalid=[]
        for key,value in hits.items():
            decision=await async_bulk_call(lambda pair:validate(*pair),(key,value))
            if type(decision) is not bool:raise TypeError("Expected boolean validation")
            if decision:valid[key]=value
            else:invalid.append(key)
        return {"hits":valid,"invalid":tuple(invalid),
                "missing":tuple(key for key in keys if key not in hits),
                "complete":len(valid)==len(keys)}
