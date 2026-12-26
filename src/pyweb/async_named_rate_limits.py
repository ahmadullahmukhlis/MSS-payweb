"""Async named rate limits with explicit backend failure handling."""
from inspect import isawaitable, iscoroutinefunction

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .distributed_rate_limit_route_contract import scoped_key
from .named_rate_limits import NamedRateLimits

PRIVATE = {"Cache-Control": "no-store"}


async def invoke(callback, *args):
    if iscoroutinefunction(callback):
        return await callback(*args)
    result = await run_in_threadpool(callback, *args)
    return await result if isawaitable(result) else result


class AsyncNamedRateLimits(NamedRateLimits):
    def __init__(self, *, retry_after=60):
        super().__init__()
        if type(retry_after) is not int or not 1 <= retry_after <= 86400:
            raise ValueError("Invalid retry interval")
        self.retry_after = retry_after

    def _snapshot(self,names):
        # No await between registry lookup and capturing the selected callbacks.
        # Configuration changes apply to subsequent requests, not in-flight checks.
        try:
            return tuple((name,*self._get(name)) for name in names)
        except KeyError:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None

    async def _decision(self,name,limiter,key):
        try:
            decision=await invoke(limiter.allow,key)
        except Exception:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        if type(decision) is not bool:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE)
        return {"allowed":decision,"namespace":name}

    async def decision_async(self,name,identity):
        _,limiter,_=self._snapshot((name,))[0]
        return await self._decision(name,limiter,scoped_key(name,identity))

    def _require(self,result):
        if not result["allowed"]:
            raise HTTPException(429,"Rate limit exceeded",headers={
                **PRIVATE,"Retry-After":str(self.retry_after)})
        return True

    async def require_async(self,name,identity):
        try:
            result=await self.decision_async(name,identity)
        except (ValueError,UnicodeError):
            raise HTTPException(400,"Invalid rate limit identity",headers=PRIVATE) from None
        return self._require(result)

    async def _identity(self,name,resolver,request):
        try:
            value=await invoke(resolver,request)
            scoped_key(name,value)
        except (ValueError,UnicodeError):
            raise HTTPException(400,"Invalid rate limit identity",headers=PRIVATE) from None
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        return value

    async def resolve_identity(self,name,request):
        _,_,resolver=self._snapshot((name,))[0]
        return await self._identity(name,resolver,request)

    def dependency(self,name):
        self._get(name)
        return self.dependencies((name,))

    def dependencies(self,names):
        names=self.require_names(names)
        async def check(request:Request):
            rows=self._snapshot(names)
            # Resolve every identity before consuming any permit. Preserve each
            # resolver/limiter pair even if a callback replaces the registry.
            keys=[scoped_key(name,await self._identity(name,resolver,request))
                  for name,limiter,resolver in rows]
            for (name,limiter,_),key in zip(rows,keys):
                self._require(await self._decision(name,limiter,key))
            return True
        return check

    async def decisions_async(self,identities):
        if not isinstance(identities,dict):
            raise ValueError("Invalid identities")
        names=self.require_names(list(identities))
        rows=self._snapshot(names)
        keys=tuple(scoped_key(name,identities[name]) for name in names)
        result={}
        for (name,limiter,_),key in zip(rows,keys):
            result[name]=await self._decision(name,limiter,key)
        return result

    @staticmethod
    def _atomic_backend(rows):
        backend=rows[0][1]
        if any(limiter is not backend for _,limiter,_ in rows) or not callable(getattr(backend,"acquire_many",None)):
            raise ValueError("Atomic policies require a shared batch limiter")
        return backend

    @staticmethod
    def _costs(names,costs):
        if costs is None:return dict.fromkeys(names,1)
        if not isinstance(costs,dict) or set(costs)!=set(names) or any(type(v) is not int or not 1<=v<=1000000 for v in costs.values()):
            raise ValueError("Invalid permit costs")
        return dict(costs)

    async def _atomic_admit(self,backend,keys):
        try:allowed=await invoke(backend.acquire_many,keys)
        except Exception:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        if type(allowed) is not bool:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE)
        return allowed

    async def atomic_decision(self,identities,*,costs=None):
        """Consume all permits or none; the backend must guarantee atomicity."""
        if not isinstance(identities,dict):raise ValueError("Invalid identities")
        names=self.require_names(list(identities))
        rows=self._snapshot(names)
        backend=self._atomic_backend(rows)
        costs=self._costs(names,costs)
        keys={scoped_key(name,identities[name]):costs[name] for name in names}
        return {"allowed":await self._atomic_admit(backend,keys),"namespaces":names}

    async def require_atomic(self,identities,*,costs=None):
        try:result=await self.atomic_decision(identities,costs=costs)
        except (ValueError,UnicodeError):
            raise HTTPException(400,"Invalid rate limit selection",headers=PRIVATE) from None
        except KeyError:
            raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        return self._require(result)

    def atomic_dependencies(self,names,*,costs=None):
        names=self.require_names(names)
        costs=self._costs(names,costs)
        self._atomic_backend(self._snapshot(names))
        async def check(request:Request):
            rows=self._snapshot(names)
            try:backend=self._atomic_backend(rows)
            except ValueError:
                raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
            keys={}
            for name,_,resolver in rows:
                identity=await self._identity(name,resolver,request)
                keys[scoped_key(name,identity)]=costs[name]
            return self._require({"allowed":await self._atomic_admit(backend,keys)})
        return check

    def atomic_dependency(self,name,*,cost=1):
        return self.atomic_dependencies([name],costs={name:cost})

    def clone(self):
        result = AsyncNamedRateLimits(retry_after=self.retry_after)
        result._policies = dict(self._policies)
        return result
