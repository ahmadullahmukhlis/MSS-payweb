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
    async def remember(self,key,loader,*,fresh_seconds,stale_seconds,stale_on_error=False,force=False,timeout=30):
        validate_lifetimes(fresh_seconds,stale_seconds)
        if not callable(loader) or type(stale_on_error) is not bool or type(force) is not bool or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
            raise ValueError("Invalid refresh policy")
        async with self.scope.key_scope(key):
            state,row,_=await self._read(key)
            if state=="fresh" and not force:return row["value"]
            try:
                timer=asyncio.timeout(timeout)
                async with timer:value=await _invoke(loader)
                if timer.expired():raise TimeoutError("Refresh timed out")
            except Exception:
                if stale_on_error:
                    state,row,_=await self._read(key)
                    if state=="stale":return row["value"]
                raise
            return await self._put(key,value,fresh_seconds,stale_seconds)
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
    async def close(self,*,timeout=None):
        await self.scope.close(timeout=timeout)
