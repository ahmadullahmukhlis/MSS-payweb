"""Event-loop-local named HTTP client registry.

Factories must not recursively access this registry. Close and shutdown require
the caller to drain in-flight requests first. Borrowed clients retain ownership.
"""
import asyncio
from inspect import isawaitable
from .http_client_registry import _name
from .http_client_async import AsyncServiceHttp


class AsyncHttpClients:
    def __init__(self):
        self._factories={}
        self._clients={}
        self._lock=asyncio.Lock()
        self._loop=None
        self._closed=False

    def _check(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Registry belongs to another event loop")
        if self._closed:raise RuntimeError("Registry closed")

    async def register(self,name,factory):
        await self.register_many({name:factory})
        return self

    async def register_many(self,factories):
        self._check()
        if not isinstance(factories,dict) or not 1<=len(factories)<=100:
            raise ValueError("Invalid factory inventory")
        rows={_name(k):v for k,v in factories.items()}
        if any(not callable(v) for v in rows.values()):raise TypeError("Expected factories")
        async with self._lock:
            self._check()
            if rows.keys()&self._factories.keys():raise ValueError("Duplicate service")
            if len(rows)+len(self._factories)>100:raise ValueError("Service budget exceeded")
            self._factories.update(rows)
        return self

    async def names(self):
        self._check()
        async with self._lock:
            self._check()
            return tuple(self._factories)

    async def has(self,name):
        name=_name(name)
        return name in await self.names()

    async def resolved(self,name):
        self._check();name=_name(name)
        async with self._lock:
            self._check()
            return name in self._clients

    async def catalog(self):
        self._check()
        async with self._lock:
            self._check()
            return {name:{"resolved":name in self._clients} for name in self._factories}

    async def _resolve(self,name):
        if name not in self._clients:
            value=self._factories[name]()
            if isawaitable(value):value=await value
            if not isinstance(value,AsyncServiceHttp):raise TypeError("Expected AsyncServiceHttp")
            if value.client.is_closed:raise RuntimeError("HTTP client closed")
            self._clients[name]=value
        return self._clients[name]

    async def client(self,name):
        self._check();name=_name(name)
        async with self._lock:
            self._check()
            return await self._resolve(name)

    async def warm(self,names):
        self._check()
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
            raise ValueError("Invalid service selection")
        rows=tuple(_name(n) for n in names)
        if len(set(rows))!=len(rows):raise ValueError("Duplicate service")
        async with self._lock:
            self._check()
            if any(n not in self._factories for n in rows):raise KeyError("Unknown service")
            return {n:await self._resolve(n) for n in rows}

    async def close(self,name):
        self._check();name=_name(name)
        async with self._lock:
            self._check()
            value=self._clients.get(name)
            if value is None:return False
            await value.close()
            del self._clients[name]
            return True

    async def shutdown(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Registry belongs to another event loop")
        async with self._lock:
            self._closed=True
            errors=[]
            for name,value in tuple(self._clients.items()):
                try:
                    await value.close()
                except Exception as exc:errors.append(exc)
                else:del self._clients[name]
            if errors:raise ExceptionGroup("Failed to close HTTP clients",errors)

    async def __aenter__(self):
        self._check()
        return self

    async def __aexit__(self,*exc):
        await self.shutdown()
