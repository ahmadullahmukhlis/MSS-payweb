"""Event-loop-local named HTTP client registry.

Factories cannot recursively access this registry. Close and shutdown require
the caller to drain in-flight requests first. Borrowed clients retain ownership.
"""
import asyncio
import math
from contextlib import asynccontextmanager
from contextvars import ContextVar
from inspect import isawaitable
from .http_client_registry import _name
from .http_client_async import AsyncServiceHttp


class AsyncHttpClients:
    def __init__(self):
        self._factories={}
        self._factory_context=ContextVar('pyweb_http_factory', default=None)
        self._clients={}
        self._lock=asyncio.Lock()
        self._loop=None
        self._closed=False
        self._borrowed={}
        self._draining=set()
        self._idle=asyncio.Event()
        self._idle.set()

    def _reject_factory_reentry(self):
        marker = self._factory_context.get()
        if marker is not None and marker[0]:
            raise RuntimeError("HTTP service factory cannot reenter its registry")

    def _check(self):
        self._reject_factory_reentry()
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
        if name in self._draining:raise RuntimeError("Service draining")
        if name not in self._clients:
            marker = [True]
            token = self._factory_context.set(marker)
            try:
                value=self._factories[name]()
                if isawaitable(value):value=await value
            finally:
                marker[0] = False
                self._factory_context.reset(token)
            if not isinstance(value,AsyncServiceHttp):raise TypeError("Expected AsyncServiceHttp")
            if value.client.is_closed:raise RuntimeError("HTTP client closed")
            self._clients[name]=value
        if self._clients[name].client.is_closed:
            raise RuntimeError('HTTP client closed')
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
            if name in self._draining or self._borrowed.get(name,0):
                raise RuntimeError("Service in use or draining")
            value=self._clients.get(name)
            if value is None:return False
            await value.close()
            del self._clients[name]
            return True

    async def shutdown(self):
        self._reject_factory_reentry()
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Registry belongs to another event loop")
        async with self._lock:
            if self._borrowed or self._draining:
                raise RuntimeError("Services in use or draining")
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


    @asynccontextmanager
    async def borrow(self,name):
        """Track managed use until the context exits, including cancellation.

        A returned client must not escape this context. Legacy client() and
        warm() are untracked, and their callers still own request draining.
        """
        self._check();name=_name(name)
        async with self._lock:
            self._check()
            value=await self._resolve(name)
            self._borrowed[name]=self._borrowed.get(name,0)+1
        try:
            yield value
        finally:
            # All updates are on the registry loop, without a suspension
            # point. Even repeated cancellation cannot skip release.
            remaining=self._borrowed[name]-1
            if remaining:self._borrowed[name]=remaining
            else:del self._borrowed[name]
            self._idle.set()

    async def request(self,name,method,path,**options):
        async with self.borrow(name) as service:
            return await service.request(method,path,**options)

    @asynccontextmanager
    async def stream(self,name,path,**options):
        async with self.borrow(name) as service:
            async with service.stream(path,**options) as response:
                yield response

    async def usage(self):
        self._check()
        async with self._lock:
            self._check()
            return {name:{"active":self._borrowed.get(name,0),
                          "draining":name in self._draining,
                          "resolved":name in self._clients}
                    for name in self._factories}

    async def close_when_idle(self,name,*,timeout=30):
        """Stop new acquisitions, wait for tracked uses, then close.

        Timeout applies to drain and close, not to legacy untracked users.
        On timeout or cancellation the draining flag is released.
        """
        self._check();name=_name(name)
        if type(timeout) not in (float,int) or not math.isfinite(timeout) or not 0<timeout<=3600:
            raise ValueError("Invalid drain timeout")
        marked=False
        try:
            async with asyncio.timeout(timeout):
                async with self._lock:
                    self._check()
                    if name in self._draining:raise RuntimeError("Service draining")
                    if name not in self._clients:return False
                    self._draining.add(name)
                    marked=True
                while self._borrowed.get(name,0):
                    self._idle.clear()
                    await self._idle.wait()
                async with self._lock:
                    self._check()
                    await self._clients[name].close()
                    del self._clients[name]
                    return True
        finally:
            if marked:self._draining.discard(name)

    @staticmethod
    def _selection(names):
        if not isinstance(names, (tuple, list)) or not 1 <= len(names) <= 100:
            raise ValueError("Invalid service selection")
        result = tuple(_name(name) for name in names)
        if len(set(result)) != len(result):
            raise ValueError("Duplicate service")
        return result

    async def register_if_missing(self, name, factory):
        self._check()
        name = _name(name)
        if not callable(factory):
            raise TypeError("Expected factory")
        async with self._lock:
            self._check()
            if name in self._factories:
                return False
            if len(self._factories) >= 100:
                raise ValueError("Service budget exceeded")
            self._factories[name] = factory
            return True

    async def resolved_names(self):
        self._check()
        async with self._lock:
            self._check()
            return tuple(name for name in self._factories if name in self._clients)

    async def unresolved_names(self):
        self._check()
        async with self._lock:
            self._check()
            return tuple(name for name in self._factories if name not in self._clients)

    async def require_names(self, names):
        self._check()
        names = self._selection(names)
        async with self._lock:
            self._check()
            if any(name not in self._factories for name in names):
                raise KeyError("Unknown service")
            return names

    async def warm_all(self):
        self._check()
        async with self._lock:
            self._check()
            return {name: await self._resolve(name) for name in self._factories}

    async def warm_unresolved(self):
        self._check()
        async with self._lock:
            self._check()
            return {name: await self._resolve(name) for name in self._factories
                    if name not in self._clients}

    def _require_idle(self, names):
        if any(name not in self._factories for name in names):
            raise KeyError("Unknown service")
        if any(name in self._draining or self._borrowed.get(name, 0) for name in names):
            raise RuntimeError("Service in use or draining")

    async def _close_selected(self, names):
        closed = {}
        for name in names:
            service = self._clients.get(name)
            if service is None:
                closed[name] = False
            else:
                await service.close()
                del self._clients[name]
                closed[name] = True
        return closed

    async def close_many(self, names):
        """Preflight all names before closing; I/O failures may leave partial progress."""
        self._check()
        names = self._selection(names)
        async with self._lock:
            self._check()
            self._require_idle(names)
            return await self._close_selected(names)

    async def unregister_many(self, names):
        """Close selected clients before removing their registrations."""
        self._check()
        names = self._selection(names)
        async with self._lock:
            self._check()
            self._require_idle(names)
            await self._close_selected(names)
            for name in names:
                del self._factories[name]
            return names

    async def replace_factory(self, name, factory):
        self._check()
        name = _name(name)
        if not callable(factory):
            raise TypeError("Expected factory")
        async with self._lock:
            self._check()
            self._require_idle((name,))
            await self._close_selected((name,))
            self._factories[name] = factory
            return self

    async def restart(self, name):
        self._check()
        name = _name(name)
        async with self._lock:
            self._check()
            self._require_idle((name,))
            await self._close_selected((name,))
            return await self._resolve(name)

    @staticmethod
    def _drain_timeout(timeout):
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=3600:
            raise ValueError("Invalid drain timeout")
        return timeout

    @asynccontextmanager
    async def _drain_selection(self,names,timeout):
        self._check()
        names=self._selection(names)
        timeout=self._drain_timeout(timeout)
        marked=False
        timer=asyncio.timeout(timeout)
        try:
            async with timer:
                async with self._lock:
                    self._check()
                    if any(n not in self._factories for n in names):raise KeyError("Unknown service")
                    if self._draining.intersection(names):raise RuntimeError("Service draining")
                    self._draining.update(names);marked=True
                while any(self._borrowed.get(n,0) for n in names):
                    self._idle.clear()
                    await self._idle.wait()
                if timer.expired():raise TimeoutError("Service drain expired")
                yield names,timer
            if timer.expired():raise TimeoutError("Service drain expired")
        finally:
            if marked:self._draining.difference_update(names)

    async def close_many_when_idle(self,names,*,timeout=30):
        """Block new acquisitions for all selected services before draining.

        Close failures can leave partial progress. Registrations remain.
        Legacy client() references are not tracked.
        """
        async with self._drain_selection(names,timeout) as (selected,timer):
            async with self._lock:
                self._check()
                result={}
                for name in selected:
                    if timer.expired():raise TimeoutError("Service drain expired")
                    result.update(await self._close_selected((name,)))
                return result

    async def unregister_many_when_idle(self,names,*,timeout=30):
        async with self._drain_selection(names,timeout) as (selected,timer):
            async with self._lock:
                self._check()
                for name in selected:
                    if timer.expired():raise TimeoutError("Service drain expired")
                    await self._close_selected((name,))
                if timer.expired():raise TimeoutError("Service drain expired")
                for name in selected:del self._factories[name]
                return selected

    async def replace_many_when_idle(self,factories,*,timeout=30):
        if not isinstance(factories,dict) or not 1<=len(factories)<=100 or any(not callable(fn) for fn in factories.values()):
            raise ValueError("Invalid service factories")
        factories=dict(factories)
        async with self._drain_selection(tuple(factories),timeout) as (selected,timer):
            async with self._lock:
                self._check()
                for name in selected:
                    if timer.expired():raise TimeoutError("Service drain expired")
                    await self._close_selected((name,))
                if timer.expired():raise TimeoutError("Service drain expired")
                self._factories.update(factories)
                return selected

    async def retry_request(self,name,method,path,**options):
        """Keep the managed borrow alive throughout all retry attempts."""
        async with self.borrow(name) as service:
            return await service.retry_request(method,path,**options)
