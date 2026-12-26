"""Explicit dependency-aware asynchronous managed resources."""
import asyncio
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
from graphlib import TopologicalSorter
from inspect import isawaitable
from math import isfinite
from types import MappingProxyType

@dataclass(frozen=True)
class ResourceSpec:
    factory:object
    dependencies:tuple=()
    expected:type|None=None

class AsyncResourceGraph:
    """Each scope opens fresh resources in dependency order and closes LIFO.

    Factories receive a read-only mapping of direct dependencies. They may
    return sync/async context managers or awaitable context managers. They
    must be trusted application code and must not suppress body exceptions.
    Synchronous callbacks must not block the event loop.
    """
    def __init__(self,specs):
        if not isinstance(specs,dict) or not 1<=len(specs)<=100:
            raise ValueError("Invalid resource inventory")
        rows=dict(specs)
        for name,spec in rows.items():
            if not isinstance(name,str) or not 1<=len(name)<=128 or not isinstance(spec,ResourceSpec) or not callable(spec.factory):
                raise ValueError("Invalid resource")
            deps=spec.dependencies
            if not isinstance(deps,tuple) or len(deps)>100 or any(not isinstance(k,str) or k not in rows for k in deps) or len(set(deps))!=len(deps):
                raise ValueError("Invalid resource dependencies")
            if spec.expected is not None and not isinstance(spec.expected,type):raise TypeError("Expected resource type")
        self._specs=MappingProxyType(rows)
        self._order=tuple(TopologicalSorter({k:v.dependencies for k,v in rows.items()}).static_order())

    def names(self):return tuple(self._specs)

    def catalog(self):
        return {k:{"dependencies":v.dependencies,"typed":v.expected is not None} for k,v in self._specs.items()}

    def _targets(self,targets):
        if targets is None:return self.names()
        if not isinstance(targets,(tuple,list)) or not 1<=len(targets)<=100 or any(not isinstance(n,str) or n not in self._specs for n in targets) or len(set(targets))!=len(targets):
            raise ValueError("Invalid resource selection")
        return tuple(targets)

    def order(self,targets=None):
        pending=list(self._targets(targets));needed=set()
        while pending:
            name=pending.pop()
            if name in needed:continue
            needed.add(name);pending.extend(self._specs[name].dependencies)
        return tuple(n for n in self._order if n in needed)

    def dependents(self,name):
        if name not in self._specs:raise KeyError(name)
        return tuple(n for n,v in self._specs.items() if name in v.dependencies)

    def subset(self,targets):
        return AsyncResourceGraph({n:self._specs[n] for n in self.order(targets)})

    @staticmethod
    def _timeout(value):
        if type(value) not in (int,float) or not isfinite(value) or not 0<value<=300:
            raise ValueError("Invalid resource deadline")
        return value

    @asynccontextmanager
    async def scope(self,targets=None,*,seconds=30):
        targets=self._targets(targets)
        order=self.order(targets)
        seconds=self._timeout(seconds)
        values={};failure=None
        # Acquisition and body share a deadline; cleanup is outside it so
        # resources can unwind even after the deadline expires.
        async with AsyncExitStack() as stack:
            try:
                timer=asyncio.timeout(seconds)
                async with timer:
                    for name in order:
                        spec=self._specs[name]
                        manager=spec.factory(MappingProxyType({d:values[d] for d in spec.dependencies}))
                        if isawaitable(manager):manager=await manager
                        if timer.expired():raise TimeoutError("Resource acquisition expired")
                        value=await stack.enter_async_context(manager) if hasattr(manager,"__aenter__") else stack.enter_context(manager)
                        if timer.expired():raise TimeoutError("Resource acquisition expired")
                        if spec.expected is not None and not isinstance(value,spec.expected):raise TypeError("Resource type mismatch")
                        values[name]=value
                    yield MappingProxyType({n:values[n] for n in targets})
                if timer.expired():raise TimeoutError("Resource scope expired")
            except BaseException as exc:
                failure=exc
                raise
        # An exit handler must not convert a failed resource operation to success.
        if failure is not None:raise failure

    @asynccontextmanager
    async def authorized_scope(self,targets,*,actor,authorize,authorization_timeout=5,seconds=30):
        targets=self._targets(targets);order=self.order(targets)
        seconds=self._timeout(seconds)
        authorization_timeout=self._timeout(authorization_timeout)
        if actor is None or not callable(authorize):raise PermissionError("Resource access denied")
        timer=asyncio.timeout(authorization_timeout)
        async with timer:
            for name in order:
                allowed=authorize(actor,name)
                if isawaitable(allowed):allowed=await allowed
                if timer.expired():raise TimeoutError("Resource authorization expired")
                if allowed is not True:raise PermissionError("Resource access denied")
        if timer.expired():raise TimeoutError("Resource authorization expired")
        async with self.scope(targets,seconds=seconds) as values:yield values

    async def call(self,targets,callback,*,seconds=30):
        if not callable(callback):raise TypeError("Expected callback")
        async with self.scope(targets,seconds=seconds) as values:
            result=callback(values)
            return await result if isawaitable(result) else result

    async def call_authorized(self,targets,callback,*,actor,authorize,**options):
        if not callable(callback):raise TypeError("Expected callback")
        async with self.authorized_scope(targets,actor=actor,authorize=authorize,**options) as values:
            result=callback(values)
            return await result if isawaitable(result) else result

    def dependency(self,targets,*,current_user,authorize,seconds=30,authorization_timeout=5):
        from fastapi import Depends,HTTPException
        targets=self._targets(targets)
        self._timeout(seconds);self._timeout(authorization_timeout)
        if not callable(current_user) or not callable(authorize):raise TypeError("Explicit authorization required")
        async def resolve(actor=Depends(current_user)):
            # Only translate admission errors, never errors from the endpoint.
            async with AsyncExitStack() as stack:
                try:
                    values=await stack.enter_async_context(self.authorized_scope(targets,actor=actor,authorize=authorize,seconds=seconds,authorization_timeout=authorization_timeout))
                except PermissionError:raise HTTPException(403,"Resource denied",headers={"Cache-Control":"no-store"}) from None
                except TimeoutError:raise HTTPException(503,"Resource unavailable",headers={"Cache-Control":"no-store"}) from None
                yield values
        return resolve
