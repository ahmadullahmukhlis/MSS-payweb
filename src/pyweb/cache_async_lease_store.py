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
    def __init__(self,*,maximum=10000,clock=time.monotonic,max_waiters=1000):
        if type(maximum) is not int or not 1<=maximum<=100000 or not callable(clock):raise ValueError("Invalid lease budget")
        if type(max_waiters) is not int or not 1<=max_waiters<=10000:raise ValueError("Invalid waiter budget")
        self.max_waiters=max_waiters;self._waiters=0
        self.maximum=maximum;self.clock=clock;self._rows={};self._lock=asyncio.Lock();self._loop=None;self._last=None
        self._changed=asyncio.Condition(self._lock)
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
        if expired:self._changed.notify_all()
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
            rows={k:AsyncLease(t,expiry) for k,t in tokens.items()};self._rows.update(rows)
            self._changed.notify_all();return rows
    async def renew(self,key,token,*,ttl=60):
        rows=await self.renew_many({key:token},ttl=ttl)
        return None if rows is None else rows[key]
    async def release_many(self,tokens):
        tokens=self._tokens(tokens)
        async with self._lock:
            self._prune(self._now())
            if not self._owns(tokens):return False
            for key in tokens:del self._rows[key]
            self._changed.notify_all()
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
    async def wait_many(self,keys,*,ttl=60,timeout=10,poll=0.1):
        """Wait for all requested keys, without holding partial leases.

        Waiters are bounded and not FIFO. Expiry uses the configured clock;
        the waiting deadline uses the event loop's monotonic clock.
        """
        keys=self._keys(keys)
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<=timeout<=300 or type(poll) not in (int,float) or not math.isfinite(poll) or not .001<=poll<=5:
            raise ValueError("Invalid lease waiting policy")
        loop=asyncio.get_running_loop()
        deadline=loop.time()+timeout
        async with self._changed:
            now=self._now();self._expiry(now,ttl)
            self._prune(now)
            if self._waiters>=self.max_waiters:raise OverflowError("Lease waiter capacity exhausted")
            self._waiters+=1
            try:
                while True:
                    now=self._now();self._prune(now)
                    if not any(k in self._rows for k in keys) and len(self._rows)+len(keys)<=self.maximum:
                        if timeout>0 and loop.time()>=deadline:return None
                        expiry=self._expiry(now,ttl)
                        rows={k:AsyncLease(token_urlsafe(24),expiry) for k in keys}
                        self._rows.update(rows)
                        return rows
                    remaining=deadline-loop.time()
                    if remaining<=0:return None
                    try:
                        async with asyncio.timeout(min(poll,remaining)):
                            await self._changed.wait()
                    except TimeoutError:pass
            finally:self._waiters-=1

    async def wait(self,key,**options):
        rows=await self.wait_many([key],**options)
        return None if rows is None else rows[key]

    async def statistics(self):
        async with self._lock:
            self._prune(self._now())
            return {"active":len(self._rows),"available":self.maximum-len(self._rows),
                    "waiters":self._waiters,"maximum_waiters":self.max_waiters}

    async def require_owned(self,tokens):
        if not await self.owns_many(tokens):raise RuntimeError("Lease ownership lost")
        return True

    @asynccontextmanager
    async def scope(self,keys,*,ttl=60,wait_timeout=None):
        rows=await self.acquire_many(keys,ttl=ttl) if wait_timeout is None else await self.wait_many(keys,ttl=ttl,timeout=wait_timeout)
        if rows is None:raise RuntimeError("Lease unavailable")
        owned=tuple(rows.items())
        try:yield dict(rows)
        finally:
            # Release independently: expiry of one key cannot strand others.
            for key,row in owned:await self.release(key,row.token)

    async def inspect_many(self,keys):
        """Atomic metadata snapshot for selected keys; never returns tokens."""
        keys=self._keys(keys)
        async with self._lock:
            now=self._now();self._prune(now)
            return {k:{"held":k in self._rows,"remaining":self._rows[k].expires_at-now if k in self._rows else 0} for k in keys}

    async def release_owned_many(self,tokens):
        """Release matching live leases independently, leaving others intact."""
        tokens=self._tokens(tokens)
        async with self._lock:
            self._prune(self._now())
            removed=tuple(k for k,t in tokens.items() if k in self._rows and compare_digest(self._rows[k].token,t))
            for k in removed:del self._rows[k]
            if removed:self._changed.notify_all()
            return removed
