"""Namespace isolation for the asynchronous cache backend contract."""
from collections.abc import Mapping
from inspect import isawaitable
from .cache_namespace_service_adapter import NamespacedCache
from .cache_async_aside import _ttl


class AsyncNamespacedCache:
    def __init__(self, backend, namespace):
        if any(not callable(getattr(backend,name,None)) for name in ("get","put","forget")):
            raise TypeError("Expected asynchronous cache backend")
        self.backend=backend
        self._namespace=NamespacedCache(backend,namespace)

    def key(self,key):
        return self._namespace.key(key)

    def child(self,namespace):
        result=AsyncNamespacedCache(self.backend,namespace)
        result._namespace=self._namespace.child(namespace)
        return result

    async def _invoke(self,method,*args,**kwargs):
        fn=getattr(self.backend,method,None)
        if not callable(fn):
            raise NotImplementedError("Cache backend lacks "+method)
        result=fn(*args,**kwargs)
        if not isawaitable(result):
            raise TypeError("Expected asynchronous cache operation")
        return await result

    def _keys(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500:
            raise ValueError("Invalid cache selection")
        names={key:self.key(key) for key in keys}
        if len(names)!=len(keys):
            raise ValueError("Duplicate keys")
        return names

    def _values(self,values):
        if not isinstance(values,Mapping) or not 1<=len(values)<=500:
            raise ValueError("Invalid value inventory")
        return {self.key(key):value for key,value in values.items()}

    async def get(self,key,default=None):
        return await self._invoke("get",self.key(key),default)

    async def put(self,key,value,ttl=60):
        return await self._invoke("put",self.key(key),value,_ttl(ttl))

    async def forget(self,key):
        return await self._invoke("forget",self.key(key))

    async def contains(self,key):
        missing=object()
        return await self.get(key,missing) is not missing

    async def add(self,key,value,ttl=60):
        return await self._invoke("add",self.key(key),value,_ttl(ttl))

    async def pull(self,key,default=None):
        return await self._invoke("pull",self.key(key),default)

    async def get_many(self,keys):
        names=self._keys(keys)
        result=await self._invoke("get_many",tuple(names.values()))
        return {name:result[key] for name,key in names.items() if key in result}

    async def put_many(self,values,*,ttl=60):
        return await self._invoke("put_many",self._values(values),ttl=_ttl(ttl))

    async def compare_exchange(self,key,expected,replacement,*,ttl=60):
        return await self._invoke("compare_exchange",self.key(key),expected,replacement,ttl=_ttl(ttl))

    async def compare_delete(self,key,expected):
        return await self._invoke("compare_delete",self.key(key),expected)

    async def ttl(self,key):
        return await self._invoke("ttl",self.key(key))

    async def touch(self,key,ttl=60):
        return await self._invoke("touch",self.key(key),_ttl(ttl))

    async def forget_many(self,keys):
        names=self._keys(keys)
        result=await self._invoke("forget_many",tuple(names.values()))
        return {name:result[key] for name,key in names.items()}

    async def compare_exchange_many(self,expected,replacements,*,ttl=60):
        old,new=self._values(expected),self._values(replacements)
        if old.keys()!=new.keys():raise ValueError("Invalid comparison inventory")
        return await self._invoke("compare_exchange_many",old,new,ttl=_ttl(ttl))

    async def compare_delete_many(self,expected):
        return await self._invoke("compare_delete_many",self._values(expected))

    async def add_many(self,values,*,ttl=60):
        return await self._invoke("add_many",self._values(values),ttl=_ttl(ttl))

    async def touch_many(self,keys,*,ttl=60):
        names=self._keys(keys)
        result=await self._invoke("touch_many",tuple(names.values()),ttl=_ttl(ttl))
        return {name:result[key] for name,key in names.items()}

    async def pull_many(self,keys,*,require_all=False):
        if type(require_all) is not bool:raise ValueError("Invalid pull policy")
        names=self._keys(keys)
        result=await self._invoke("pull_many",tuple(names.values()),require_all=require_all)
        return None if result is None else {name:result[key] for name,key in names.items() if key in result}

    async def increment_many(self,amounts,*,initial=0,ttl=60):
        names={key:self.key(key) for key in amounts} if isinstance(amounts,Mapping) and 1<=len(amounts)<=500 else None
        if names is None:raise ValueError("Invalid counter inventory")
        result=await self._invoke("increment_many",{v:amounts[k] for k,v in names.items()},initial=initial,ttl=_ttl(ttl))
        return {name:result[key] for name,key in names.items()}

    async def peek_many(self,keys):
        names=self._keys(keys)
        result=await self._invoke("peek_many",tuple(names.values()))
        return {name:result[key] for name,key in names.items() if key in result}

    async def lookup_report(self,keys):
        names=self._keys(keys)
        hits=await self.get_many(tuple(names))
        return {"hits":hits,"missing":tuple(k for k in names if k not in hits)}

    async def require_many(self,keys):
        report=await self.lookup_report(keys)
        if report["missing"]:raise LookupError("Cache entry missing")
        return report["hits"]

    async def contains_all(self,keys):
        return not (await self.lookup_report(keys))["missing"]


    async def compare_states(self,changes,*,allow_evict=False):
        return await self._invoke("compare_states",self._values(changes),allow_evict=allow_evict)

    async def preview_states(self,changes,*,allow_evict=False):
        values=self._values(changes)
        result=await self._invoke("preview_states",values,allow_evict=allow_evict)
        return {"ready":result["ready"],"capacity":result["capacity"],
                "matches":{key:result["matches"][self.key(key)] for key in changes}}

    async def replace(self,key,value,ttl=60):
        return await self._invoke("replace",self.key(key),value,_ttl(ttl))

    async def increment(self,key,amount=1,*,initial=0,ttl=60):
        if type(amount) is not int or type(initial) is not int:raise ValueError("Expected integer counter")
        return await self._invoke("increment",self.key(key),amount,initial=initial,ttl=_ttl(ttl))

    async def decrement(self,key,amount=1,*,initial=0,ttl=60):
        if type(amount) is not int or amount<0 or type(initial) is not int:raise ValueError("Invalid decrement")
        return await self._invoke("decrement",self.key(key),amount,initial=initial,ttl=_ttl(ttl))

    async def decrement_many(self,amounts,*,initial=0,ttl=60):
        if not isinstance(amounts,Mapping) or not 1<=len(amounts)<=500 or any(type(v) is not int or v<0 for v in amounts.values()):
            raise ValueError("Invalid decrements")
        return await self.increment_many({k:-v for k,v in amounts.items()},initial=initial,ttl=ttl)

    async def require(self,key):
        missing=object()
        value=await self.get(key,missing)
        if value is missing:raise LookupError("Cache entry missing")
        return value

    async def present_keys(self,keys):
        names=self._keys(keys)
        rows=await self.peek_many(tuple(names))
        return tuple(k for k in names if k in rows)

    async def missing_keys(self,keys):
        names=self._keys(keys)
        rows=await self.peek_many(tuple(names))
        return tuple(k for k in names if k not in rows)

    async def contains_any(self,keys):
        return bool(await self.present_keys(keys))

    async def ttl_many(self,keys):
        """Per-key observations, not an atomic snapshot."""
        names=self._keys(keys)
        return {k:await self._invoke("ttl",v) for k,v in names.items()}

    async def compare_states_authorized(self,changes,*,actor,authorize,allow_evict=False):
        """Preflight every logical key before an atomic backend state change."""
        from copy import deepcopy
        if type(allow_evict) is not bool:raise ValueError("Invalid eviction policy")
        self._values(changes)
        snapshot=deepcopy(dict(changes))
        if actor is None or not callable(authorize):raise PermissionError("Cache mutation denied")
        for key,change in snapshot.items():
            decision=authorize(actor,key,deepcopy(change))
            if isawaitable(decision):decision=await decision
            if decision is not True:raise PermissionError("Cache mutation denied")
        return await self.compare_states(snapshot,allow_evict=allow_evict)
