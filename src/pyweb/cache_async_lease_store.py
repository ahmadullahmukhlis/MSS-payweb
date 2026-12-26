"""Event-loop-local non-evicting asynchronous lease registry."""
import asyncio
import math
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from secrets import token_urlsafe
from hmac import compare_digest

@dataclass(frozen=True)
class AsyncLease:
    token:str
    expires_at:float

class AsyncLeaseStore:
    """Cooperative leases, not fencing tokens or distributed locks."""
    def __init__(self,*,maximum=10000,clock=time.monotonic):
        if type(maximum) is not int or not 1<=maximum<=100000 or not callable(clock):raise ValueError("Invalid lease budget")
        self.maximum=maximum;self.clock=clock;self._rows={};self._lock=asyncio.Lock();self._loop=None;self._last=None
    def _now(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Lease store belongs to another event loop")
        now=self.clock()
        if type(now) not in (int,float) or not math.isfinite(now) or self._last is not None and now<self._last:raise ValueError("Invalid lease clock")
        self._last=now;return now
    def _keys(self,keys):
        if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=min(1000,self.maximum) or any(not isinstance(k,str) or not 1<=len(k)<=512 for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid lease keys")
        return tuple(keys)
    def _tokens(self,tokens):
        if not isinstance(tokens,dict):raise ValueError("Invalid lease tokens")
        keys=self._keys(list(tokens))
        if any(not isinstance(v,str) or not 1<=len(v)<=128 or not v.isascii() for v in tokens.values()):raise ValueError("Invalid lease tokens")
        return {k:tokens[k] for k in keys}
    def _expiry(self,now,ttl):
        if type(ttl) not in (int,float) or not math.isfinite(ttl) or not 0<ttl<=86400 or not math.isfinite(now+ttl) or now+ttl<=now:raise ValueError("Invalid lease duration")
        return now+ttl
    def _prune(self,now):
        expired=tuple(k for k,v in self._rows.items() if v.expires_at<=now)
        for key in expired:del self._rows[key]
        return expired
    def _owns(self,tokens):
        return all(k in self._rows and compare_digest(self._rows[k].token,t) for k,t in tokens.items())
    async def acquire_many(self,keys,*,ttl=60):
        keys=self._keys(keys)
        async with self._lock:
            now=self._now();expiry=self._expiry(now,ttl);self._prune(now)
            if any(k in self._rows for k in keys) or len(self._rows)+len(keys)>self.maximum:return None
            leases={k:AsyncLease(token_urlsafe(24),expiry) for k in keys}
            self._rows.update(leases);return leases
    async def acquire(self,key,*,ttl=60):
        rows=await self.acquire_many([key],ttl=ttl)
        return None if rows is None else rows[key]
    async def renew_many(self,tokens,*,ttl=60):
        tokens=self._tokens(tokens)
        async with self._lock:
            now=self._now();expiry=self._expiry(now,ttl);self._prune(now)
            if not self._owns(tokens):return None
            rows={k:AsyncLease(t,expiry) for k,t in tokens.items()};self._rows.update(rows);return rows
    async def renew(self,key,token,*,ttl=60):
        rows=await self.renew_many({key:token},ttl=ttl)
        return None if rows is None else rows[key]
    async def release_many(self,tokens):
        tokens=self._tokens(tokens)
        async with self._lock:
            self._prune(self._now())
            if not self._owns(tokens):return False
            for key in tokens:del self._rows[key]
            return True
    async def release(self,key,token):return await self.release_many({key:token})
    async def owns_many(self,tokens):
        tokens=self._tokens(tokens)
        async with self._lock:
            self._prune(self._now());return self._owns(tokens)
    async def remaining(self,key):
        self._keys([key])
        async with self._lock:
            now=self._now();self._prune(now)
            return self._rows[key].expires_at-now if key in self._rows else 0
    async def inventory(self):
        async with self._lock:
            self._prune(self._now())
            return {k:v.expires_at for k,v in self._rows.items()}
    async def prune(self):
        async with self._lock:return self._prune(self._now())
    @asynccontextmanager
    async def scope(self,keys,*,ttl=60):
        rows=await self.acquire_many(keys,ttl=ttl)
        if rows is None:raise RuntimeError("Lease unavailable")
        try:yield rows
        finally:
            # Release independently: expiry of one key cannot strand others.
            for key,row in rows.items():await self.release(key,row.token)
