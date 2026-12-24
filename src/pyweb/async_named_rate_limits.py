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

    def clone(self):
        result = AsyncNamedRateLimits(retry_after=self.retry_after)
        result._policies = dict(self._policies)
        return result
