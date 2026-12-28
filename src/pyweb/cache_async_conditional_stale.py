"""Compare-and-swap stale-cache refresh for backends with atomic state changes."""
import asyncio
import math
from copy import deepcopy
from .cache_async_stale import AsyncStaleCache
from .cache_async_aside import _invoke
from .cache_async_local_backend import CacheStateChange
from .cache_stale_refresh_policy import validate_lifetimes,validate_record,record_status

class RefreshConflict(RuntimeError):
    """The cached record no longer matches the refresh snapshot."""

class ConditionalStaleCache(AsyncStaleCache):
    """Opt-in value-based CAS; use an atomic shared backend across workers.

    Does not prevent ABA (an identical record restored during loading).
    No distributed lock, exactly-once loading, or automatic conflict retry.
    A conflict never overwrites a newer value. Missing/expired records are
    inserted only if still absent; a previously present row that disappears
    causes a conflict, even if it expired naturally.
    """
    def __init__(self,backend,**options):
        if any(not callable(getattr(backend,n,None)) for n in ("peek_many","compare_states")):
            raise TypeError("Atomic state backend required")
        super().__init__(backend,**options)

    async def _snapshot(self,key):
        rows=await _invoke(self.backend.peek_many,(key,))
        exists=key in rows
        row=deepcopy(rows[key]) if exists else None
        if exists:validate_record(row)
        now=self._now()
        return exists,row,record_status(row,now),now

    async def _cas(self,key,change):
        # compare_states has a keyword-only optional eviction policy.
        result=await self.backend.compare_states({key:change},allow_evict=False)
        if type(result) is not bool:raise RuntimeError("Invalid atomic cache response")
        return result

    async def conditional_refresh(self,key,loader,*,fresh_seconds,stale_seconds,
                                  force=False,timeout=30,stale_on_error=False,fallback_errors=None):
        validate_lifetimes(fresh_seconds,stale_seconds)
        if not callable(loader) or type(force) is not bool or type(stale_on_error) is not bool or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
            raise ValueError("Invalid refresh policy")
        errors=self._fallback_errors(fallback_errors)
        async with self.scope.key_scope(key):
            exists,row,state,_=await self._snapshot(key)
            if state=="fresh" and not force:return {"state":"fresh","value":row["value"],"error_type":None}
            try:
                timer=asyncio.timeout(timeout)
                async with timer:value=await _invoke(loader)
                if timer.expired():raise TimeoutError("Refresh expired")
            except errors as exc:
                if stale_on_error:
                    _,current,current_state,_=await self._snapshot(key)
                    if current_state=="stale":return {"state":"stale","value":current["value"],"error_type":type(exc).__name__}
                raise
            now=self._now()
            replacement=validate_record({"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds})
            change=CacheStateChange(exists=exists,expected=row,value=replacement,ttl=fresh_seconds+stale_seconds)
            if await self._cas(key,change):return {"state":"refreshed","value":value,"error_type":None}
            _,current,current_state,_=await self._snapshot(key)
            if current_state=="fresh":
                return {"state":"concurrent-fresh","value":current["value"],"error_type":None}
            raise RefreshConflict("Cache changed during refresh")

    async def remember_conditional(self,key,loader,**options):
        return (await self.conditional_refresh(key,loader,**options))["value"]

    async def invalidate_if_stale(self,key):
        """Delete only the exact stale record observed by this operation."""
        async with self.scope.key_scope(key):
            exists,row,state,_=await self._snapshot(key)
            if not exists or state!="stale":return False
            return await self._cas(key,CacheStateChange(exists=True,expected=row,remove=True,ttl=None))

    async def refresh_authorized(self,key,loader,*,actor,authorize,**options):
        from inspect import isawaitable
        from .cache_async_aside import _key
        _key(key)
        if actor is None or not callable(authorize):raise PermissionError("Refresh denied")
        allowed=authorize(actor,key)
        if isawaitable(allowed):allowed=await allowed
        if allowed is not True:raise PermissionError("Refresh denied")
        return await self.conditional_refresh(key,loader,**options)


    async def refresh_many_authorized(self,loaders,*,actor,authorize,concurrency=8,**options):
        """Authorize the full selection before starting bounded CAS refreshes."""
        if actor is None or not callable(authorize):raise PermissionError("Refresh denied")
        if not isinstance(loaders,dict) or not 1<=len(loaders)<=100 or any(not callable(fn) for fn in loaders.values()):
            raise ValueError("Invalid loader inventory")
        if type(concurrency) is not int or not 1<=concurrency<=32:
            raise ValueError("Invalid concurrency")
        rows=dict(loaders)
        self._selection(list(rows))
        from inspect import isawaitable
        for key in rows:
            decision=authorize(actor,key)
            if isawaitable(decision):decision=await decision
            if decision is not True:raise PermissionError("Refresh denied")
        limit=asyncio.Semaphore(concurrency)
        async def refresh(key,loader):
            async with limit:return await self.conditional_refresh(key,loader,**options)
        async with asyncio.TaskGroup() as group:
            tasks={key:group.create_task(refresh(key,loader)) for key,loader in rows.items()}
        return {key:task.result() for key,task in tasks.items()}
