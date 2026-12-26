"""Process-local asynchronous token bucket with atomic multi-key admission."""
import asyncio
import math
import time
from dataclasses import dataclass

@dataclass(frozen=True)
class BucketDecision:
    allowed:bool
    remaining:float
    retry_after:int

class AsyncTokenBucket:
    """Use one event loop. Use a distributed backend for cross-worker limits.

    Only fully refilled idle buckets may be evicted; capacity exhaustion
    refuses new identities instead of resetting active rate limits.
    """
    def __init__(self,capacity,refill_per_second,*,maximum_keys=10000,clock=time.monotonic):
        if type(capacity) is not int or not 1<=capacity<=1000000:
            raise ValueError("Invalid capacity")
        if type(refill_per_second) not in (int,float) or not math.isfinite(refill_per_second) or not .000001<=refill_per_second<=1000000:
            raise ValueError("Invalid refill rate")
        if type(maximum_keys) is not int or not 1<=maximum_keys<=1000000 or not callable(clock):
            raise ValueError("Invalid bucket budget")
        self.capacity=capacity;self.rate=refill_per_second;self.maximum_keys=maximum_keys
        self.clock=clock;self._rows={};self._last=None;self._loop=None;self._lock=asyncio.Lock()

    def _now(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Limiter belongs to another event loop")
        now=self.clock()
        if type(now) not in (int,float) or not math.isfinite(now) or self._last is not None and now<self._last:
            raise ValueError("Invalid limiter clock")
        self._last=now
        return now

    def _key(self,key):
        if not isinstance(key,str) or not 1<=len(key.encode())<=512 or any(ord(c)<32 or ord(c)==127 for c in key):
            raise ValueError("Invalid bucket key")
        return key

    def _cost(self,cost):
        if type(cost) is not int or not 1<=cost<=self.capacity:raise ValueError("Invalid permit cost")
        return cost

    def _balance(self,key,now):
        row=self._rows.get(key)
        return float(self.capacity) if row is None else min(self.capacity,row[0]+(now-row[1])*self.rate)

    def _decision(self,balance,cost):
        return BucketDecision(balance>=cost,balance,math.ceil(max(0,cost-balance)/self.rate))

    def _prune(self,now):
        keys=[key for key in self._rows if self._balance(key,now)>=self.capacity]
        for key in keys:del self._rows[key]
        return len(keys)

    async def inspect(self,key,*,cost=1):
        key=self._key(key);cost=self._cost(cost)
        async with self._lock:
            now=self._now()
            return self._decision(self._balance(key,now),cost)

    async def acquire_many(self,costs):
        if not isinstance(costs,dict) or not 1<=len(costs)<=min(1000,self.maximum_keys):
            raise ValueError("Invalid permit selection")
        costs={self._key(k):self._cost(v) for k,v in costs.items()}
        async with self._lock:
            now=self._now();self._prune(now)
            balances={k:self._balance(k,now) for k in costs}
            if any(balances[k]<v for k,v in costs.items()):
                return False
            if len(self._rows)+sum(k not in self._rows for k in costs)>self.maximum_keys:
                return False
            for key,cost in costs.items():self._rows[key]=(balances[key]-cost,now)
            return True

    async def allow(self,key):
        return await self.acquire_many({self._key(key):1})

    async def acquire(self,key,cost=1):
        return await self.acquire_many({self._key(key):self._cost(cost)})

    async def reset(self,key):
        """Trusted administrative operation; never expose without authorization."""
        key=self._key(key)
        async with self._lock:
            self._now();return self._rows.pop(key,None) is not None

    async def prune(self):
        async with self._lock:return self._prune(self._now())

    async def statistics(self):
        async with self._lock:
            self._prune(self._now())
            return {"active":len(self._rows),"available_keys":self.maximum_keys-len(self._rows)}
