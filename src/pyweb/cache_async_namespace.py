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
