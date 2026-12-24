"""Process-local async cache with isolated JSON values and explicit byte budgets."""
import asyncio
import json
import math
import time
from collections import OrderedDict
from collections.abc import Mapping

from .cache_async_aside import _key, _ttl
from .cache_json_codec import canonical_cache_bytes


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
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError("Invalid cache clock")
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
