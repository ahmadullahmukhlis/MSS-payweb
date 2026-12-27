"""Process-local async cache with isolated JSON values and explicit byte budgets."""
import asyncio
import json
import math
import time
from dataclasses import dataclass
from collections import OrderedDict
from collections.abc import Mapping

from .cache_async_aside import _key, _ttl
from .cache_json_codec import canonical_cache_bytes


@dataclass(frozen=True)
class CacheStateChange:
    exists: bool
    expected: object = None
    value: object = None
    remove: bool = False
    ttl: int | None = 60


class AsyncLocalCache:
    def __init__(self, *, max_items=1000, max_bytes=16777216,
                 max_value_bytes=1048576, clock=time.monotonic):
        if (type(max_items) is not int or not 1 <= max_items <= 100000
                or type(max_bytes) is not int or not 1 <= max_bytes <= 268435456
                or type(max_value_bytes) is not int or not 1 <= max_value_bytes <= max_bytes
                or not callable(clock)):
            raise ValueError("Invalid cache budget")
        self._items = OrderedDict()
        self._bytes = 0
        self._clock = clock
        self._max_items = max_items
        self._max_bytes = max_bytes
        self._max_value_bytes = max_value_bytes
        self._lock = asyncio.Lock()
        self._loop = None
        self._closed = False
        self._last_clock = None

    def _check(self):
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        if loop is not self._loop or self._closed:
            raise RuntimeError("Cache unavailable")

    def _encode(self, value):
        return canonical_cache_bytes(value,maximum=self._max_value_bytes)

    def _now(self):
        value = self._clock()
        if (type(value) not in (int, float) or not math.isfinite(value)
                or self._last_clock is not None and value < self._last_clock):
            raise ValueError("Invalid cache clock")
        self._last_clock = value
        return value

    def _remove(self, key):
        row = self._items.pop(key, None)
        if row is not None:
            self._bytes -= len(row[1])
        return row

    def _prune(self, now):
        for key, (until, _) in tuple(self._items.items()):
            if until <= now:
                self._remove(key)

    def _write(self, key, raw, until):
        self._remove(key)
        self._items[key] = (until, raw)
        self._bytes += len(raw)
        while len(self._items) > self._max_items or self._bytes > self._max_bytes:
            self._remove(next(iter(self._items)))

    async def get(self, key, default=None):
        _key(key); self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            row = self._items.get(key)
            if row is None:
                return default
            self._items.move_to_end(key)
            return json.loads(row[1])

    async def put(self, key, value, ttl=60):
        _key(key); _ttl(ttl); self._check()
        raw = self._encode(value)
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            self._write(key, raw, now + ttl)
            return True

    async def add(self, key, value, ttl=60):
        _key(key); _ttl(ttl); self._check()
        raw = self._encode(value)
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            if key in self._items:
                return False
            self._write(key, raw, now + ttl)
            return True

    async def forget(self, key):
        _key(key); self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            return self._remove(key) is not None

    async def pull(self, key, default=None):
        _key(key); self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            row = self._remove(key)
            return default if row is None else json.loads(row[1])

    async def compare_exchange(self, key, expected, replacement, *, ttl=60):
        _key(key); _ttl(ttl); self._check()
        old, new = self._encode(expected), self._encode(replacement)
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            row = self._items.get(key)
            if row is None or row[1] != old:
                return False
            self._write(key, new, now + ttl)
            return True

    async def put_many(self, values, *, ttl=60):
        _ttl(ttl); self._check()
        if not isinstance(values, Mapping) or not 1 <= len(values) <= min(1000, self._max_items):
            raise ValueError("Invalid batch")
        rows = [(_key(k), self._encode(v)) for k, v in values.items()]
        if sum(len(raw) for _, raw in rows) > self._max_bytes:
            raise ValueError("Batch exceeds budget")
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            for key, _ in rows:
                self._remove(key)
            for key, raw in rows:
                self._write(key, raw, now + ttl)
            return len(rows)

    async def get_many(self, keys):
        """Return only present entries, preserving the requested key order."""
        self._check()
        if not isinstance(keys,(list,tuple)) or len(keys)>1000:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(k) for k in keys)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check();self._prune(self._now())
            result={}
            for key in keys:
                if key in self._items:
                    result[key]=json.loads(self._items[key][1])
                    self._items.move_to_end(key)
            return result

    async def touch(self,key,ttl=60):
        """Extend a live entry without changing its value."""
        _key(key);_ttl(ttl);self._check()
        async with self._lock:
            self._check();now=self._now();self._prune(now)
            row=self._items.get(key)
            if row is None:return False
            self._items[key]=(now+ttl,row[1])
            self._items.move_to_end(key)
            return True

    async def compare_delete(self,key,expected):
        """Delete only a matching live JSON value under the backend lock."""
        _key(key);self._check()
        raw=self._encode(expected)
        async with self._lock:
            self._check();self._prune(self._now())
            row=self._items.get(key)
            if row is None or row[1]!=raw:return False
            self._remove(key)
            return True

    async def ttl(self, key):
        _key(key); self._check()
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            row = self._items.get(key)
            return None if row is None else row[0] - now

    async def statistics(self):
        self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            return {"items": len(self._items), "value_bytes": self._bytes,
                    "max_items": self._max_items, "max_bytes": self._max_bytes}

    async def close(self):
        self._check()
        async with self._lock:
            self._items.clear()
            self._bytes = 0
            self._closed = True


    async def replace(self, key, value, ttl=60):
        """Replace a live entry only."""
        _key(key); _ttl(ttl); self._check()
        raw=self._encode(value)
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            if key not in self._items:
                return False
            self._write(key,raw,now+ttl)
            return True

    async def increment(self,key,amount=1,*,initial=0,ttl=60):
        """Atomically update an integer, preserving a live entry's expiration."""
        _key(key); _ttl(ttl); self._check()
        if type(amount) is not int or type(initial) is not int:
            raise ValueError("Expected integer counter")
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            row=self._items.get(key)
            value=initial if row is None else json.loads(row[1])
            if type(value) is not int:
                raise TypeError("Cache entry is not an integer counter")
            result=value+amount
            if not -(2**63)<=result<2**63:
                raise OverflowError("Counter exceeds signed 64-bit range")
            raw=self._encode(result)
            self._write(key,raw,now+ttl if row is None else row[0])
            return result

    async def decrement(self,key,amount=1,**options):
        if type(amount) is not int or amount<0:
            raise ValueError("Expected nonnegative integer decrement")
        return await self.increment(key,-amount,**options)

    async def forget_many(self,keys):
        """Validate the full key inventory before mutating the cache."""
        self._check()
        if not isinstance(keys,(tuple,list)) or len(keys)>1000:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(key) for key in keys)
        if len(set(keys))!=len(keys):
            raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check(); self._prune(self._now())
            return {key:self._remove(key) is not None for key in keys}


    async def compare_exchange_many(self,expected,replacements,*,ttl=60):
        """Replace a complete live matching key set or leave it untouched.

        Unrelated entries may be evicted according to the normal LRU budget;
        all admitted replacement entries fit together before any mutation.
        """
        _ttl(ttl); self._check()
        if (not isinstance(expected,Mapping) or not isinstance(replacements,Mapping)
                or not 1<=len(expected)<=min(1000,self._max_items)
                or expected.keys()!=replacements.keys()):
            raise ValueError("Invalid comparison inventory")
        rows=[(_key(k),self._encode(v),self._encode(replacements[k])) for k,v in expected.items()]
        if sum(len(new) for _,_,new in rows)>self._max_bytes:
            raise ValueError("Replacement batch exceeds budget")
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            if any(k not in self._items or self._items[k][1]!=old for k,old,_ in rows):
                return False
            for key,_,_ in rows:
                self._remove(key)
            for key,_,new in rows:
                self._write(key,new,now+ttl)
            return True

    async def compare_delete_many(self,expected):
        """Remove all live matching entries, or none of the selected entries."""
        self._check()
        if not isinstance(expected,Mapping) or not 1<=len(expected)<=1000:
            raise ValueError("Invalid comparison inventory")
        rows=[(_key(k),self._encode(v)) for k,v in expected.items()]
        async with self._lock:
            self._check(); self._prune(self._now())
            if any(k not in self._items or self._items[k][1]!=raw for k,raw in rows):
                return False
            for key,_ in rows:
                self._remove(key)
            return True

    async def touch_many(self,keys,*,ttl=60):
        """Refresh expiration for existing entries using a single clock snapshot."""
        _ttl(ttl); self._check()
        if not isinstance(keys,(tuple,list)) or len(keys)>1000:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(k) for k in keys)
        if len(set(keys))!=len(keys):
            raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            result={}
            for key in keys:
                row=self._items.get(key)
                result[key]=row is not None
                if row is not None:
                    self._items[key]=(now+ttl,row[1])
                    self._items.move_to_end(key)
            return result


    async def add_many(self, values, *, ttl=60):
        """Insert every absent key together, or do not insert any."""
        _ttl(ttl); self._check()
        if not isinstance(values,Mapping) or not 1<=len(values)<=min(1000,self._max_items):
            raise ValueError("Invalid batch")
        rows=[(_key(k),self._encode(v)) for k,v in values.items()]
        if sum(len(raw) for _,raw in rows)>self._max_bytes:
            raise ValueError("Batch exceeds budget")
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            if any(k in self._items for k,_ in rows):
                return False
            for key,raw in rows:
                self._write(key,raw,now+ttl)
            return True

    async def pull_many(self, keys, *, require_all=False):
        """Consume selected entries, optionally requiring every key to exist."""
        self._check()
        if type(require_all) is not bool or not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=1000:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(k) for k in keys)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check(); self._prune(self._now())
            if require_all and any(k not in self._items for k in keys):
                return None
            result={k:json.loads(self._items[k][1]) for k in keys if k in self._items}
            for key in result:
                self._remove(key)
            return result

    async def increment_many(self, amounts, *, initial=0, ttl=60):
        """Atomically adjust counters, preserving expiration for existing entries."""
        _ttl(ttl); self._check()
        if (not isinstance(amounts,Mapping) or not 1<=len(amounts)<=min(1000,self._max_items)
                or type(initial) is not int or not -(2**63)<=initial<2**63):
            raise ValueError("Invalid counter batch")
        changes=tuple((_key(k),v) for k,v in amounts.items())
        if any(type(v) is not int or not -(2**63)<=v<2**63 for _,v in changes):
            raise ValueError("Invalid counter delta")
        async with self._lock:
            self._check(); now=self._now(); self._prune(now)
            prepared=[]
            for key,delta in changes:
                row=self._items.get(key)
                value=initial if row is None else json.loads(row[1])
                if type(value) is not int:raise TypeError("Cache entry is not an integer counter")
                value+=delta
                if not -(2**63)<=value<2**63:raise OverflowError("Counter exceeds signed 64-bit range")
                prepared.append((key,value,self._encode(value),now+ttl if row is None else row[0]))
            if sum(len(raw) for _,_,raw,_ in prepared)>self._max_bytes:
                raise ValueError("Counter batch exceeds budget")
            for key,_,_,_ in prepared:
                self._remove(key)
            for key,_,raw,until in prepared:
                self._write(key,raw,until)
            return {key:value for key,value,_,_ in prepared}

    async def peek_many(self, keys):
        """Read live entries without changing their eviction order."""
        self._check()
        if not isinstance(keys,(list,tuple)) or len(keys)>1000:
            raise ValueError("Invalid cache selection")
        keys=tuple(_key(k) for k in keys)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check(); self._prune(self._now())
            return {k:json.loads(self._items[k][1]) for k in keys if k in self._items}


    def _state_plan(self,changes):
        if not isinstance(changes,Mapping) or not 1<=len(changes)<=min(1000,self._max_items):
            raise ValueError("Invalid state inventory")
        rows=[];total=0
        for key,change in changes.items():
            _key(key)
            if (not isinstance(change,CacheStateChange) or type(change.exists) is not bool
                    or type(change.remove) is not bool
                    or not change.exists and (change.expected is not None or change.remove or change.ttl is None)
                    or change.remove and change.value is not None):
                raise ValueError("Invalid state change")
            if change.ttl is not None:_ttl(change.ttl)
            expected=self._encode(change.expected) if change.exists else None
            replacement=None if change.remove else self._encode(change.value)
            total+=sum(len(v) for v in (expected,replacement) if v is not None)
            if total>self._max_bytes*2:raise ValueError("State inventory exceeds budget")
            rows.append((key,expected,replacement,change.ttl))
        if sum(len(new) for _,_,new,_ in rows if new is not None)>self._max_bytes:
            raise ValueError("Replacement inventory exceeds budget")
        return tuple(rows)

    def _state_check(self,plan,now,allow_evict):
        rows=[];size=self._bytes;count=len(self._items)
        for key,expected,new,ttl in plan:
            current=self._items.get(key)
            matches=(current is None if expected is None else
                     current is not None and current[1]==expected)
            if current is not None:
                size-=len(current[1]);count-=1
            if new is not None:
                size+=len(new);count+=1
            rows.append((key,matches,new,
                         (current[0] if current is not None else now) if ttl is None else now+ttl))
        capacity=allow_evict or (size<=self._max_bytes and count<=self._max_items)
        return rows,capacity

    async def preview_states(self,changes,*,allow_evict=False):
        """Inspect conditions and capacity without touching live LRU order."""
        self._check()
        if type(allow_evict) is not bool:raise ValueError("Invalid eviction policy")
        plan=self._state_plan(changes)
        async with self._lock:
            self._check();now=self._now();self._prune(now)
            rows,capacity=self._state_check(plan,now,allow_evict)
            matches={key:matched for key,matched,_,_ in rows}
            return {"ready":capacity and all(matches.values()),"capacity":capacity,"matches":matches}

    async def compare_states(self,changes,*,allow_evict=False):
        """Atomically mix absent inserts, matching updates and deletions.

        Default admission refuses eviction of unrelated entries. Expired
        entries may be pruned even if the transaction does not match.
        """
        self._check()
        if type(allow_evict) is not bool:raise ValueError("Invalid eviction policy")
        plan=self._state_plan(changes)
        async with self._lock:
            self._check();now=self._now();self._prune(now)
            rows,capacity=self._state_check(plan,now,allow_evict)
            if not capacity or not all(row[1] for row in rows):return False
            for key,_,_,_ in rows:self._remove(key)
            for key,_,new,until in rows:
                if new is not None:self._write(key,new,until)
            return True

    async def has(self, key):
        """Check existence, including stored null, without changing recency."""
        _key(key); self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            return key in self._items

    async def ttl_many(self, keys):
        """Inspect remaining lifetimes using one clock snapshot."""
        self._check()
        if not isinstance(keys, (tuple, list)) or len(keys) > 1000:
            raise ValueError("Invalid cache selection")
        keys = tuple(_key(key) for key in keys)
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate cache keys")
        async with self._lock:
            self._check(); now = self._now(); self._prune(now)
            return {key: self._items[key][0] - now if key in self._items else None for key in keys}

    async def flush(self):
        """Remove all entries and release their byte budget."""
        self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            count = len(self._items)
            self._items.clear()
            self._bytes = 0
            return count

    async def evict_oldest(self, count):
        if type(count) is not int or count < 0:
            raise ValueError("Invalid eviction count")
        self._check()
        async with self._lock:
            self._check(); self._prune(self._now())
            keys = tuple(self._items)[:count]
            for key in keys:
                self._remove(key)
            return keys

    async def prune_expired(self):
        """Explicitly reclaim expired entries and report how many were removed."""
        self._check()
        async with self._lock:
            self._check()
            before = len(self._items)
            self._prune(self._now())
            return before - len(self._items)
