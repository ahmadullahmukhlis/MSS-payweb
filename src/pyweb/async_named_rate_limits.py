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

    async def decision_async(self, name, identity):
        limiter, _ = self._get(name)
        key = scoped_key(name, identity)
        try:
            decision = await invoke(limiter.allow, key)
        except Exception:
            raise HTTPException(503, "Rate limiter unavailable", headers=PRIVATE) from None
        if type(decision) is not bool:
            raise HTTPException(503, "Rate limiter unavailable", headers=PRIVATE)
        return {"allowed": decision, "namespace": name}

    async def require_async(self, name, identity):
        try:
            result = await self.decision_async(name, identity)
        except (ValueError, UnicodeError):
            raise HTTPException(400, "Invalid rate limit identity", headers=PRIVATE) from None
        if not result["allowed"]:
            raise HTTPException(429, "Rate limit exceeded", headers={
                **PRIVATE, "Retry-After": str(self.retry_after)})
        return True

    async def resolve_identity(self, name, request):
        _, resolver = self._get(name)
        try:
            value = await invoke(resolver, request)
            scoped_key(name, value)
        except (ValueError, UnicodeError):
            raise HTTPException(400, "Invalid rate limit identity", headers=PRIVATE) from None
        return value

    def dependency(self, name):
        self._get(name)
        async def check(request: Request):
            value = await self.resolve_identity(name, request)
            return await self.require_async(name, value)
        return check

    def dependencies(self, names):
        names = self.require_names(names)
        async def check(request: Request):
            # Resolve and validate all identities before consuming any permit.
            identities = [await self.resolve_identity(name, request) for name in names]
            for name, identity in zip(names, identities):
                await self.require_async(name, identity)
            return True
        return check

    async def decisions_async(self, identities):
        if not isinstance(identities, dict):
            raise ValueError("Invalid identities")
        names = self.require_names(list(identities))
        for name in names:
            scoped_key(name, identities[name])
        result = {}
        for name in names:
            result[name] = await self.decision_async(name, identities[name])
        return result

    def clone(self):
        result = AsyncNamedRateLimits(retry_after=self.retry_after)
        result._policies = dict(self._policies)
        return result
