"""Async fresh/stale cache windows with coalesced, caller-owned refresh."""
import asyncio
import math
import time
from .cache_async_aside import AsyncCacheAside,_invoke,_key
from .cache_stale_refresh_policy import validate_lifetimes,record_status,validate_record

class AsyncStaleCache:
    """No detached refresh tasks. Use a dedicated namespace and epoch clock.

    Local coalescing applies only to callers sharing this adapter. Serving
    stale data is opt-in on loader errors; expired entries are never served.
    """
    def __init__(self,backend,*,clock=time.time,max_keys=1000):
        if not callable(clock):raise TypeError("Expected clock")
        self.scope=AsyncCacheAside(backend,max_keys=max_keys)
        self.backend=backend;self.clock=clock;self._last=None
    def _now(self):
        now=self.clock()
        if type(now) not in (int,float) or not math.isfinite(now) or not 0<=now<2**53 or self._last is not None and now<self._last:
            raise ValueError("Invalid cache clock")
        self._last=now
        return now
    async def _read(self,key):
        record=await _invoke(self.backend.get,key,None)
        now=self._now();state=record_status(record,now)
        return state,record,now
    async def _put(self,key,value,fresh_seconds,stale_seconds):
        now=self._now()
        record=validate_record({"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds})
        await _invoke(self.backend.put,key,record,fresh_seconds+stale_seconds)
        return value
    async def put(self,key,value,*,fresh_seconds,stale_seconds):
        validate_lifetimes(fresh_seconds,stale_seconds)
        async with self.scope.key_scope(key):
            return await self._put(key,value,fresh_seconds,stale_seconds)
    async def read(self,key):
        async with self.scope.key_scope(key):
            state,row,_=await self._read(key)
            return state,None if state=="miss" else row["value"]
    async def get(self,key,default=None,*,allow_stale=False):
        if type(allow_stale) is not bool:raise ValueError("Invalid stale policy")
        state,value=await self.read(key)
        return value if state=="fresh" or state=="stale" and allow_stale else default
    async def lifetime(self,key):
        async with self.scope.key_scope(key):
            state,row,now=await self._read(key)
            return {"state":state,"fresh":max(0,row["fresh_until"]-now) if row else 0,
                    "total":max(0,row["expires"]-now) if row else 0}
    async def forget(self,key):
        return await self.scope.forget(key)
    @staticmethod
    def _fallback_errors(errors):
        if errors is None:return (Exception,)
        if not isinstance(errors,tuple) or not 1<=len(errors)<=32 or any(not isinstance(e,type) or not issubclass(e,Exception) for e in errors):
            raise ValueError("Invalid fallback error selection")
        return errors

    async def remember(self,key,loader,**options):
        return (await self.remember_report(key,loader,**options))["value"]

    async def remember_report(self,key,loader,*,fresh_seconds,stale_seconds,stale_on_error=False,force=False,timeout=30,fallback_errors=None):
        validate_lifetimes(fresh_seconds,stale_seconds)
        if not callable(loader) or type(stale_on_error) is not bool or type(force) is not bool or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
            raise ValueError("Invalid refresh policy")
        errors=self._fallback_errors(fallback_errors)
        async with self.scope.key_scope(key):
            state,row,_=await self._read(key)
            if state=="fresh" and not force:return {"state":"fresh","value":row["value"],"error_type":None}
            try:
                timer=asyncio.timeout(timeout)
                async with timer:value=await _invoke(loader)
                if timer.expired():raise TimeoutError("Refresh timed out")
            except errors as exc:
                if stale_on_error:
                    state,row,_=await self._read(key)
                    if state=="stale":return {"state":"stale","value":row["value"],"error_type":type(exc).__name__}
                raise
            value=await self._put(key,value,fresh_seconds,stale_seconds)
            return {"state":"refreshed","value":value,"error_type":None}
    async def remember_many(self,loaders,*,concurrency=8,**options):
        if not isinstance(loaders,dict) or not 1<=len(loaders)<=100 or any(not callable(fn) for fn in loaders.values()) or type(concurrency) is not int or not 1<=concurrency<=32:
            raise ValueError("Invalid loader inventory")
        rows=dict(loaders)
        for key in rows:_key(key)
        sem=asyncio.Semaphore(concurrency)
        async def load(key,fn):
            async with sem:return await self.remember(key,fn,**options)
        async with asyncio.TaskGroup() as group:
            tasks={key:group.create_task(load(key,fn)) for key,fn in rows.items()}
        return {key:task.result() for key,task in tasks.items()}
    @staticmethod
    def _selection(keys):
        if not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=100:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(k) for k in keys)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate cache key")
        return keys

    async def read_many(self,keys):
        keys=self._selection(keys)
        # Per-key consistency only; this is not a backend-wide snapshot.
        return {key:await self.read(key) for key in keys}

    async def freshness_report(self,keys):
        rows=await self.read_many(keys)
        return {state:tuple(k for k,(s,_) in rows.items() if s==state)
                for state in ("fresh","stale","miss")}

    async def get_many(self,keys,*,allow_stale=False):
        if type(allow_stale) is not bool:raise ValueError("Invalid stale policy")
        return {k:v for k,(state,v) in (await self.read_many(keys)).items()
                if state=="fresh" or state=="stale" and allow_stale}

    async def refresh_report(self,loaders,*,fresh_seconds,stale_seconds,
                             concurrency=8,stale_on_error=False,force=False,
                             timeout=30,fallback_errors=None,settled=False):
        validate_lifetimes(fresh_seconds,stale_seconds)
        if not isinstance(loaders,dict) or not 1<=len(loaders)<=100 or any(not callable(fn) for fn in loaders.values()) or type(concurrency) is not int or not 1<=concurrency<=32:
            raise ValueError("Invalid loader inventory")
        if any(type(v) is not bool for v in (settled,stale_on_error,force)) or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
            raise ValueError("Invalid refresh policy")
        self._fallback_errors(fallback_errors)
        self._selection(list(loaders))
        rows=dict(loaders)
        sem=asyncio.Semaphore(concurrency)
        async def load(key,fn):
            async with sem:
                try:
                    return await self.remember_report(key,fn,fresh_seconds=fresh_seconds,
                        stale_seconds=stale_seconds,stale_on_error=stale_on_error,force=force,
                        timeout=timeout,fallback_errors=fallback_errors)
                except Exception as exc:
                    if not settled:raise
                    return {"state":"failed","value":None,"error_type":type(exc).__name__}
        async with asyncio.TaskGroup() as group:
            tasks={k:group.create_task(load(k,fn)) for k,fn in rows.items()}
        return {k:task.result() for k,task in tasks.items()}


    async def authorized_read_many(self,keys,*,actor,authorize,allow_stale=False):
        """Authorize every key before any read, then apply the stale policy."""
        if actor is None or not callable(authorize):
            raise PermissionError("Cache access denied")
        if type(allow_stale) is not bool:raise ValueError("Invalid stale policy")
        keys=self._selection(keys)
        for key in keys:
            if await _invoke(authorize,actor,key) is not True:
                raise PermissionError("Cache access denied")
        return await self.get_many(keys,allow_stale=allow_stale)

    async def close(self,*,timeout=None):
        await self.scope.close(timeout=timeout)
