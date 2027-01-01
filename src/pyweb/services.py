from .watcher_hooks import observed, run_scheduled
import time, threading, smtplib, json
from collections import defaultdict, deque
from pathlib import Path
from email.message import EmailMessage
from fastapi import HTTPException
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.responses import HTMLResponse
from .filesystem import Storage
from .s3_storage import S3Storage

class Cache:
    def __init__(self): self._data={}; self._lock=threading.RLock(); self._loading=set()
    @observed('cache','put')
    def put(self,key,value,ttl=60):
        import math
        if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):
            raise ValueError("Invalid TTL")
        with self._lock: self._data[key]=(value,time.monotonic()+ttl)
    @observed('cache','get')
    def get(self,key,default=None):
        with self._lock:
            value=self._data.get(key)
            if value and value[1]>time.monotonic(): return value[0]
            self._data.pop(key,None); return default
    def has(self,key):
        """Determine whether a live key exists, including cached None."""
        with self._lock:
            entry=self._data.get(key)
            if entry is None:return False
            if entry[1]<=time.monotonic():
                self._data.pop(key,None)
                return False
            return True

    def touch(self,key,ttl=60):
        """Renew a live entry's expiration without changing its value."""
        import math
        if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):
            raise ValueError("Invalid TTL")
        with self._lock:
            now=time.monotonic()
            entry=self._data.get(key)
            if entry is None or entry[1]<=now:
                self._data.pop(key,None)
                return False
            self._data[key]=(entry[0],now+ttl)
            return True

    def ttl(self,key):
        """Return remaining seconds, or None for a missing or expired key."""
        with self._lock:
            entry=self._data.get(key)
            if entry is None:return None
            remaining=entry[1]-time.monotonic()
            if remaining<=0:
                self._data.pop(key,None)
                return None
            return remaining

    def prune(self,*,limit=500):
        """Remove up to limit expired entries under one lock."""
        if type(limit) is not int or not 1<=limit<=10000:
            raise ValueError("Invalid cache prune limit")
        with self._lock:
            now=time.monotonic()
            from itertools import islice
            keys=list(islice((key for key,entry in self._data.items() if entry[1]<=now),limit))
            for key in keys:del self._data[key]
            return len(keys)

    def forget_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid cache key selection")
        with self._lock:
            now=time.monotonic()
            removed=0
            for key in keys:
                entry=self._data.pop(key,None)
                if entry is not None and entry[1]>now:removed+=1
            return removed

    def put_many(self,values,ttl=60):
        """Publish a bounded mapping under a single lock and expiry."""
        import math
        if not isinstance(values,dict) or len(values)>500 or any(not isinstance(k,str) or not k for k in values):
            raise ValueError("Invalid cache batch")
        if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):
            raise ValueError("Invalid TTL")
        with self._lock:
            expires=time.monotonic()+ttl
            self._data.update({key:(value,expires) for key,value in values.items()})
        return len(values)

    def put_many_for(self,entries):
        """Publish values with individual TTLs under one lock and clock snapshot."""
        import math
        if not isinstance(entries,dict) or len(entries)>500:
            raise ValueError("Invalid cache batch")
        prepared={}
        for key,pair in entries.items():
            if not isinstance(key,str) or not key or not isinstance(pair,(tuple,list)) or len(pair)!=2:
                raise ValueError("Invalid cache batch")
            value,ttl=pair
            if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):
                raise ValueError("Invalid TTL")
            prepared[key]=(value,ttl)
        if not prepared:return 0
        with self._lock:
            now=time.monotonic()
            self._data.update({key:(value,now+ttl) for key,(value,ttl) in prepared.items()})
        return len(prepared)

    def get_many(self,keys,default=None):
        """Return selected cache values using one expiry snapshot."""
        if not isinstance(keys,(tuple,list)) or len(keys)>500:
            raise ValueError("Invalid cache key selection")
        keys=tuple(keys)
        try:unique=len(set(keys))
        except TypeError:raise ValueError("Invalid cache key selection") from None
        if unique!=len(keys):raise ValueError("Invalid cache key selection")
        with self._lock:
            now=time.monotonic()
            result={}
            for key in keys:
                entry=self._data.get(key)
                if entry is not None and entry[1]>now:result[key]=entry[0]
                else:
                    self._data.pop(key,None)
                    result[key]=default
            return result

    def add(self,key,value,ttl=60):
        """Store only if no unexpired value exists."""
        import math
        if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):raise ValueError("Invalid TTL")
        with self._lock:
            now=time.monotonic()
            old=self._data.get(key)
            if old is not None and old[1]>now:return False
            self._data[key]=(value,now+ttl)
            return True

    def increment(self,key,amount=1,*,ttl=60):
        """Increment an integer counter without extending an existing lifetime."""
        import math
        if type(amount) is not int or type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):
            raise ValueError("Invalid counter options")
        with self._lock:
            now=time.monotonic()
            entry=self._data.get(key)
            current,expires=entry if entry is not None and entry[1]>now else (0,now+ttl)
            if type(current) is not int:raise TypeError("Expected integer cache value")
            result=current+amount
            self._data[key]=(result,expires)
            return result

    def pull(self,key,default=None):
        """Read and remove a value in the same critical section."""
        with self._lock:
            entry=self._data.pop(key,None)
            return entry[0] if entry is not None and entry[1]>time.monotonic() else default

    @observed('cache','forget')
    def forget(self,key):
        with self._lock: self._data.pop(key,None)
    @observed('cache','clear')
    def clear(self):
        with self._lock: self._data.clear()
    def replace(self,key,value,*,ttl=None):
        """Replace only a live value, preserving expiry unless TTL is explicit."""
        import math
        if ttl is not None and (type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl)):
            raise ValueError("Invalid TTL")
        with self._lock:
            now=time.monotonic()
            entry=self._data.get(key)
            if entry is None or entry[1]<=now:
                self._data.pop(key,None)
                return False
            self._data[key]=(value,entry[1] if ttl is None else now+ttl)
            return True

    def remember(self,key,callback,ttl=60):
        """Compute a missing entry under the local cache lock."""
        import math
        from inspect import isawaitable,iscoroutine,isgenerator,isasyncgen
        if not callable(callback) or type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):raise ValueError("Invalid cache loader")
        with self._lock:
            if self.has(key):return self._data[key][0]
            if key in self._loading:raise RuntimeError("Recursive cache loader")
            prior=self._data.get(key)
            self._loading.add(key)
            try:value=callback()
            finally:self._loading.discard(key)
            if isawaitable(value):
                if iscoroutine(value):value.close()
                raise TypeError("Expected synchronous cache loader")
            if isgenerator(value):
                value.close()
                raise TypeError("Expected completed cache loader")
            if isasyncgen(value):
                raise TypeError("Expected completed cache loader")
            if self._data.get(key) is not prior:raise RuntimeError('Cache entry changed during load')
            self.put(key,value,ttl)
            return value

    def decrement(self,key,amount=1,*,ttl=60):
        if type(amount) is not int or amount<0:raise ValueError("Invalid decrement")
        return self.increment(key,-amount,ttl=ttl)

    def has_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid cache selection")
        with self._lock:
            now=time.monotonic()
            result={}
            for key in keys:
                entry=self._data.get(key)
                result[key]=entry is not None and entry[1]>now
                if not result[key]:self._data.pop(key,None)
            return result

    def touch_many(self,keys,ttl=60):
        import math
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid cache selection")
        if type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl):raise ValueError("Invalid TTL")
        with self._lock:
            now=time.monotonic()
            count=0
            for key in keys:
                entry=self._data.get(key)
                if entry is not None and entry[1]>now:
                    self._data[key]=(entry[0],now+ttl)
                    count+=1
                else:self._data.pop(key,None)
            return count

    def touch_many_for(self, lifetimes):
        """Renew live entries with individual TTLs after validating the full batch."""
        import math
        if not isinstance(lifetimes, dict) or len(lifetimes) > 500:
            raise ValueError("Invalid cache batch")
        entries = tuple(lifetimes.items())
        for key, ttl in entries:
            if not isinstance(key, str) or not key:
                raise ValueError("Invalid cache key")
            if type(ttl) not in (int, float) or not 0 < ttl <= 31536000 or not math.isfinite(ttl):
                raise ValueError("Invalid TTL")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key, ttl in entries:
                entry = self._data.get(key)
                live = entry is not None and entry[1] > now
                result[key] = live
                if live:
                    self._data[key] = (entry[0], now + ttl)
                else:
                    self._data.pop(key, None)
            return result

    def active_keys(self,*,prefix=None,limit=500):
        from itertools import islice
        if type(limit) is not int or not 1<=limit<=10000 or (prefix is not None and not isinstance(prefix,str)): raise ValueError('Invalid key selection')
        with self._lock:
            now=time.monotonic()
            return tuple(islice((k for k,(_,expires) in self._data.items() if expires>now and (prefix is None or isinstance(k,str) and k.startswith(prefix))),limit))

    def active_count(self):
        with self._lock:
            now=time.monotonic()
            return sum(expires>now for _,expires in self._data.values())

    def expired_count(self):
        with self._lock:
            now=time.monotonic()
            return sum(expires<=now for _,expires in self._data.values())

    def count_by_prefix(self, prefix):
        """Return active, expired and persistent counts for a string prefix."""
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("Invalid cache prefix")
        with self._lock:
            now = time.monotonic()
            active = expired = persistent = 0
            for key, (_, expiry) in self._data.items():
                if not isinstance(key, str) or not key.startswith(prefix):
                    continue
                if expiry <= now:
                    expired += 1
                else:
                    active += 1
                    if expiry == float("inf"):
                        persistent += 1
            return {"active": active, "expired": expired, "persistent": persistent}

    def present_keys(self,keys):
        return tuple(k for k,v in self.has_many(keys).items() if v)

    def missing_keys(self,keys):
        return tuple(k for k,v in self.has_many(keys).items() if not v)

    def ttl_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid key selection')
        with self._lock:
            now=time.monotonic()
            result={}
            for key in keys:
                entry=self._data.get(key)
                if entry is None or entry[1]<=now:
                    self._data.pop(key,None)
                    result[key]=None
                else:result[key]=entry[1]-now
            return result

    def compare_and_swap(self,key,expected,value):
        with self._lock:
            if not self.has(key): return False
            entry=self._data[key]
            current,expires=entry
            if type(current) is not type(expected) or current!=expected: return False
            if self._data.get(key) is not entry:return False
            self._data[key]=(value,expires)
            return True

    def compare_and_delete(self,key,expected):
        with self._lock:
            if not self.has(key): return False
            entry=self._data[key]
            current=entry[0]
            if type(current) is not type(expected) or current!=expected: return False
            if self._data.get(key) is not entry:return False
            del self._data[key]
            return True

    def pull_many(self,keys,default=None):
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid key selection')
        with self._lock:
            now=time.monotonic()
            result={}
            for key in keys:
                entry=self._data.pop(key,None)
                result[key]=entry[0] if entry is not None and entry[1]>now else default
            return result

    def pull_many_or_fail(self, keys):
        """Remove selected keys only if every key is live."""
        if not isinstance(keys, (list, tuple)) or len(keys) > 500:
            raise ValueError("Invalid cache selection")
        keys = tuple(keys)
        if any(not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Invalid cache selection")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key in keys:
                entry = self._data.get(key)
                if entry is None or entry[1] <= now:
                    raise KeyError(key)
                result[key] = entry[0]
            for key in keys:
                del self._data[key]
            return result

    def forget_prefix(self,prefix,*,limit=500):
        if not isinstance(prefix,str) or not prefix: raise ValueError('Expected nonempty prefix')
        if type(limit) is not int or limit<1:raise ValueError('Invalid key limit')
        from itertools import islice
        with self._lock:
            now=time.monotonic()
            keys=list(islice((key for key,entry in self._data.items()
                              if isinstance(key,str) and key.startswith(prefix) and entry[1]>now),min(limit,500)))
            for key in keys:del self._data[key]
            return len(keys)

    def add_many(self,values,ttl=60):
        import math
        if not isinstance(values,dict) or len(values)>500 or any(not isinstance(k,str) or not k for k in values) or type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl): raise ValueError('Invalid cache batch')
        with self._lock:
            now=time.monotonic();result={}
            for key,value in values.items():
                old=self._data.get(key)
                result[key]=old is None or old[1]<=now
                if result[key]: self._data[key]=(value,now+ttl)
            return result

    def add_many_for(self, entries):
        """Add missing or expired keys with individual TTLs under one lock."""
        import math
        if not isinstance(entries, dict) or len(entries) > 500:
            raise ValueError("Invalid cache batch")
        prepared = {}
        for key, pair in entries.items():
            if not isinstance(key, str) or not key or not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError("Invalid cache batch")
            value, ttl = pair
            if type(ttl) not in (int, float) or not 0 < ttl <= 31536000 or not math.isfinite(ttl):
                raise ValueError("Invalid TTL")
            prepared[key] = (value, ttl)
        with self._lock:
            now = time.monotonic()
            result = {}
            for key, (value, ttl) in prepared.items():
                entry = self._data.get(key)
                added = entry is None or entry[1] <= now
                result[key] = added
                if added:
                    self._data[key] = (value, now + ttl)
            return result

    def replace_many(self,values):
        if not isinstance(values,dict) or len(values)>500 or any(not isinstance(k,str) or not k for k in values): raise ValueError('Invalid cache batch')
        with self._lock:
            now=time.monotonic()
            result={}
            for key,value in values.items():
                entry=self._data.get(key)
                live=entry is not None and entry[1]>now
                result[key]=live
                if live:self._data[key]=(value,entry[1])
                else:self._data.pop(key,None)
            return result

    def replace_many_for(self, entries):
        """Replace live entries with new values and optional individual TTLs."""
        import math
        if not isinstance(entries, dict) or len(entries) > 500:
            raise ValueError("Invalid cache batch")
        prepared = {}
        for key, pair in entries.items():
            if not isinstance(key, str) or not key or not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError("Invalid cache batch")
            value, ttl = pair
            if ttl is not None and (type(ttl) not in (int, float) or not 0 < ttl <= 31536000 or not math.isfinite(ttl)):
                raise ValueError("Invalid TTL")
            prepared[key] = (value, ttl)
        with self._lock:
            now = time.monotonic()
            result = {}
            for key, (value, ttl) in prepared.items():
                entry = self._data.get(key)
                live = entry is not None and entry[1] > now
                result[key] = live
                if live:
                    self._data[key] = (value, entry[1] if ttl is None else now + ttl)
                else:
                    self._data.pop(key, None)
            return result

    def replace_many_forever(self, values):
        """Replace live entries and remove their expiration."""
        if not isinstance(values, dict) or len(values) > 500:
            raise ValueError("Invalid cache batch")
        prepared = dict(values)
        if any(not isinstance(key, str) or not key for key in prepared):
            raise ValueError("Invalid cache batch")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key, value in prepared.items():
                entry = self._data.get(key)
                live = entry is not None and entry[1] > now
                result[key] = live
                if live:
                    self._data[key] = (value, float("inf"))
                else:
                    self._data.pop(key, None)
            return result

    def increment_many(self,amounts,*,ttl=60):
        import math
        if not isinstance(amounts,dict) or len(amounts)>500 or any(not isinstance(k,str) or not k or type(v) is not int for k,v in amounts.items()) or type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl): raise ValueError('Invalid counter batch')
        with self._lock:
            now=time.monotonic();prepared={}
            for key,amount in amounts.items():
                entry=self._data.get(key);current,expires=entry if entry and entry[1]>now else (0,now+ttl)
                if type(current) is not int: raise TypeError('Expected integer cache value')
                prepared[key]=(current+amount,expires)
            self._data.update(prepared)
            return {key:value for key,(value,_) in prepared.items()}

    def increment_many_for(self, entries):
        """Atomically update integer counters with individual TTLs for new keys."""
        import math
        if not isinstance(entries, dict) or len(entries) > 500:
            raise ValueError("Invalid counter batch")
        prepared = {}
        for key, pair in entries.items():
            if not isinstance(key, str) or not key or not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError("Invalid counter batch")
            amount, ttl = pair
            if type(amount) is not int:
                raise ValueError("Invalid counter amount")
            if type(ttl) not in (int, float) or not 0 < ttl <= 31536000 or not math.isfinite(ttl):
                raise ValueError("Invalid TTL")
            prepared[key] = (amount, ttl)
        with self._lock:
            now = time.monotonic()
            changes = {}
            for key, (amount, ttl) in prepared.items():
                entry = self._data.get(key)
                current, expires = entry if entry is not None and entry[1] > now else (0, now + ttl)
                if type(current) is not int:
                    raise TypeError("Expected integer cache value")
                changes[key] = (current + amount, expires)
            self._data.update(changes)
            return {key: value for key, (value, _) in changes.items()}

    def decrement_many(self,amounts,*,ttl=60):
        if not isinstance(amounts,dict) or any(type(v) is not int or v<0 for v in amounts.values()): raise ValueError('Invalid decrements')
        return self.increment_many({k:-v for k,v in amounts.items()},ttl=ttl)

    def decrement_many_for(self, entries):
        """Atomically decrement counters with individual initial lifetimes."""
        if not isinstance(entries, dict) or len(entries) > 500:
            raise ValueError("Invalid counter batch")
        amounts = {}
        for key, pair in entries.items():
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError("Invalid counter batch")
            amount, ttl = pair
            if type(amount) is not int or amount < 0:
                raise ValueError("Invalid decrement")
            amounts[key] = (-amount, ttl)
        return self.increment_many_for(amounts)

    def remember_many(self,keys,loader,*,ttl=60):
        from .orm_tools import sync_call
        import math
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys) or not callable(loader) or type(ttl) not in (int,float) or not 0<ttl<=31536000 or not math.isfinite(ttl): raise ValueError('Invalid cache load')
        keys=tuple(keys)
        with self._lock:
            now=time.monotonic();missing=[k for k in keys if k not in self._data or self._data[k][1]<=now]
            current={k:self._data[k][0] for k in keys if k not in missing}
            if self._loading.intersection(missing):raise RuntimeError("Recursive cache loader")
            prior={k:self._data.get(k) for k in missing}
            self._loading.update(missing)
            try:values={k:sync_call(loader,k) for k in missing}
            finally:self._loading.difference_update(missing)
            if any(self._data.get(k) is not entry for k,entry in prior.items()):
                raise RuntimeError('Cache entry changed during load')
            self.put_many(values,ttl)
            return {k:current[k] if k in current else values[k] for k in keys}

    def compare_and_swap_many(self,changes):
        if not isinstance(changes,dict) or len(changes)>500 or any(not isinstance(k,str) or not k or not isinstance(pair,(tuple,list)) or len(pair)!=2 for k,pair in changes.items()): raise ValueError('Invalid cache changes')
        with self._lock:
            now=time.monotonic()
            changes={key:tuple(pair) for key,pair in changes.items()}
            entries={key:self._data.get(key) for key in changes}
            for key,(expected,_) in changes.items():
                entry=entries[key]
                if entry is None or entry[1]<=now or type(entry[0]) is not type(expected) or entry[0]!=expected: return False
            if any(self._data.get(key) is not entry for key,entry in entries.items()):return False
            for key,(_,value) in changes.items(): self._data[key]=(value,entries[key][1])
            return True

    def compare_and_swap_many_for(self, changes):
        """Replace matching live values atomically with optional individual TTLs."""
        import math
        if not isinstance(changes, dict) or len(changes) > 500:
            raise ValueError("Invalid cache changes")
        prepared = {}
        for key, triple in changes.items():
            if not isinstance(key, str) or not key or not isinstance(triple, (tuple, list)) or len(triple) != 3:
                raise ValueError("Invalid cache changes")
            expected, value, ttl = triple
            if ttl is not None and (type(ttl) not in (int, float) or not 0 < ttl <= 31536000 or not math.isfinite(ttl)):
                raise ValueError("Invalid TTL")
            prepared[key] = (expected, value, ttl)
        with self._lock:
            now = time.monotonic()
            entries = {key: self._data.get(key) for key in prepared}
            for key, (expected, _, _) in prepared.items():
                entry = entries[key]
                if entry is None or entry[1] <= now or type(entry[0]) is not type(expected) or entry[0] != expected:
                    return False
            if any(self._data.get(key) is not entry for key, entry in entries.items()):
                return False
            self._data.update({key: (value, entries[key][1] if ttl is None else now + ttl)
                               for key, (_, value, ttl) in prepared.items()})
            return True

    def rename(self,old,new,*,overwrite=False):
        if not isinstance(old,str) or not isinstance(new,str) or not old or not new or type(overwrite) is not bool: raise ValueError('Invalid cache rename')
        with self._lock:
            now=time.monotonic()
            source=self._data.get(old)
            if source is None or source[1]<=now:
                self._data.pop(old,None)
                return False
            if old==new:return True
            destination=self._data.get(new)
            if destination is not None and destination[1]>now and not overwrite:return False
            self._data[new]=self._data.pop(old)
            return True

    def copy(self,source,destination,*,overwrite=False):
        from copy import deepcopy
        if not isinstance(source,str) or not source or not isinstance(destination,str) or not destination or type(overwrite) is not bool: raise ValueError('Invalid cache copy')
        with self._lock:
            now=time.monotonic()
            entry=self._data.get(source)
            if entry is None or entry[1]<=now:
                self._data.pop(source,None)
                return False
            previous=self._data.get(destination)
            if previous is not None and previous[1]>now and not overwrite:return False
            copied=deepcopy(entry[0])
            if self._data.get(source) is not entry or self._data.get(destination) is not previous:
                raise RuntimeError("Cache entry changed during copy")
            self._data[destination]=(copied,entry[1])
            return True

    def take_first(self,keys,default=None):
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys): raise ValueError('Invalid key selection')
        with self._lock:
            now=time.monotonic()
            for key in keys:
                entry=self._data.get(key)
                if entry is not None:
                    if entry[1]<=now:
                        self._data.pop(key,None)
                        continue
                    del self._data[key]
                    return key,entry[0]
        return default

    def expiring_keys(self,seconds,*,limit=500):
        import math
        from itertools import islice
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0 or type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid expiry window')
        with self._lock:
            now=time.monotonic()
            return tuple(islice((k for k,(_,expiry) in self._data.items() if now<expiry<=now+seconds),limit))


    def put_forever(self, key, value):
        with self._lock:
            self._data[key] = (value, float("inf"))

    def persist(self, key):
        with self._lock:
            if not self.has(key):
                return False
            self._data[key] = (self._data[key][0], float("inf"))
            return True

    def persist_many(self, keys):
        """Remove expiration from selected live entries under one lock."""
        if not isinstance(keys, (list, tuple)) or len(keys) > 500:
            raise ValueError("Invalid cache selection")
        keys = tuple(keys)
        if any(not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Invalid cache selection")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key in keys:
                entry = self._data.get(key)
                live = entry is not None and entry[1] > now
                result[key] = live
                if live:
                    self._data[key] = (entry[0], float("inf"))
                else:
                    self._data.pop(key, None)
            return result

    def add_forever(self, key, value):
        with self._lock:
            if self.has(key):
                return False
            self.put_forever(key, value)
            return True

    def get_or_fail(self, key):
        with self._lock:
            if not self.has(key):
                raise KeyError(key)
            return self._data[key][0]

    def get_many_or_fail(self, keys):
        """Return selected live values or raise KeyError for the first missing key."""
        if not isinstance(keys, (list, tuple)) or len(keys) > 500:
            raise ValueError("Invalid cache selection")
        keys = tuple(keys)
        if any(not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Invalid cache selection")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key in keys:
                entry = self._data.get(key)
                if entry is None or entry[1] <= now:
                    raise KeyError(key)
                result[key] = entry[0]
            return result

    def swap(self, key, value, *, ttl=60):
        with self._lock:
            old = self.get(key)
            self.put(key, value, ttl)
            return old

    def transform_existing(self, key, callback):
        from .orm_tools import sync_call
        from copy import deepcopy
        if not callable(callback):
            raise TypeError("Expected callback")
        with self._lock:
            if not self.has(key):
                raise KeyError(key)
            entry=self._data[key]
            value, expires = entry
            updated = sync_call(callback, deepcopy(value))
            if self._data.get(key) is not entry:
                raise RuntimeError("Cache entry changed during callback")
            self._data[key] = (updated, expires)
            return updated

    def forget_if(self, key, predicate):
        from .orm_tools import sync_call
        from copy import deepcopy
        if not callable(predicate):
            raise TypeError("Expected predicate")
        with self._lock:
            if not self.has(key):return False
            entry=self._data[key]
            if sync_call(predicate,deepcopy(entry[0])) is not True:return False
            if self._data.get(key) is not entry:return False
            self._data.pop(key, None)
            return True

    def persistent_keys(self, *, limit=500):
        from itertools import islice
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("Invalid key limit")
        with self._lock:
            return tuple(islice((key for key, (_, expiry) in self._data.items() if expiry == float("inf")), limit))

    def put_many_forever(self, values):
        if not isinstance(values, dict) or len(values)>500 or any(not isinstance(k,str) or not k for k in values):
            raise ValueError("Invalid cache batch")
        with self._lock:
            self._data.update({key:(value,float("inf")) for key,value in values.items()})
        return len(values)

    def add_many_forever(self, values):
        """Insert absent or expired keys without expiration."""
        if not isinstance(values, dict) or len(values) > 500:
            raise ValueError("Invalid cache batch")
        prepared = dict(values)
        if any(not isinstance(key, str) or not key for key in prepared):
            raise ValueError("Invalid cache batch")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key, value in prepared.items():
                entry = self._data.get(key)
                added = entry is None or entry[1] <= now
                result[key] = added
                if added:
                    self._data[key] = (value, float("inf"))
            return result

    def remember_forever(self, key, loader):
        from .orm_tools import sync_call
        if not callable(loader):
            raise TypeError("Expected loader")
        with self._lock:
            if self.has(key):
                return self._data[key][0]
            if key in self._loading:raise RuntimeError("Recursive cache loader")
            prior=self._data.get(key)
            self._loading.add(key)
            try:value=sync_call(loader)
            finally:self._loading.discard(key)
            if self._data.get(key) is not prior:raise RuntimeError('Cache entry changed during load')
            self.put_forever(key,value)
            return value


    def compare_and_delete_many(self, expected):
        """Remove all selected live entries only when every expected value matches."""
        if not isinstance(expected, dict) or not 1 <= len(expected) <= 500 or any(
                not isinstance(key, str) or not key for key in expected):
            raise ValueError("Invalid cache selection")
        with self._lock:
            now = time.monotonic()
            expected=dict(expected)
            entries={key:self._data.get(key) for key in expected}
            for key, value in expected.items():
                entry = entries[key]
                if entry is None or entry[1] <= now or type(entry[0]) is not type(value) or entry[0] != value:
                    return False
            if any(self._data.get(key) is not entry for key,entry in entries.items()):return False
            for key in expected:
                del self._data[key]
            return True



    def expiry_snapshot(self, keys):
        """Inspect selected entries at one monotonic instant without modifying cache."""
        if not isinstance(keys, (list, tuple)) or len(keys) > 500 or any(
                not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Invalid key selection")
        with self._lock:
            now = time.monotonic()
            result = {}
            for key in keys:
                entry = self._data.get(key)
                if entry is None:
                    result[key] = {"state": "missing", "ttl": None}
                elif entry[1] <= now:
                    result[key] = {"state": "expired", "ttl": 0}
                elif entry[1] == float("inf"):
                    result[key] = {"state": "persistent", "ttl": None}
                else:
                    result[key] = {"state": "active", "ttl": entry[1] - now}
            return result



class RedisCache:
    def __init__(self,url,prefix='pyweb:'):
        import redis
        self.client=redis.Redis.from_url(url,decode_responses=True); self.prefix=prefix
    @observed('cache','put',also_redis=True)
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        if not isinstance(key,str) or not key:raise ValueError("Invalid cache key")
        self.client.set(self.prefix+key,json.dumps(value,allow_nan=False),ex=ttl)
    @observed('cache','get',also_redis=True)
    def get(self,key,default=None):
        self._selection([key])
        raw=self.client.get(self.prefix+key); return json.loads(raw) if raw is not None else default
    def add(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        self._selection([key])
        return bool(self.client.set(self.prefix+key,json.dumps(value,allow_nan=False),ex=ttl,nx=True))

    def pull(self,key,default=None):
        self._selection([key])
        raw=self.client.getdel(self.prefix+key)
        return default if raw is None else json.loads(raw)

    def has(self,key):
        """Check key existence without decoding its stored value."""
        self._selection([key])
        return bool(self.client.exists(self.prefix+key))

    def ttl(self,key):
        """Return remaining seconds, None if absent, or infinity if persistent."""
        self._selection([key])
        value=self.client.pttl(self.prefix+key)
        if value==-2:return None
        if value==-1:return float("inf")
        return value/1000

    def touch(self,key,ttl=60):
        """Renew a live Redis key without reading or replacing its value."""
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        self._selection([key])
        return bool(self.client.expire(self.prefix+key,ttl))

    def put_many(self,values,ttl=60):
        """Preflight all values, then publish using a Redis transaction."""
        if not isinstance(values,dict) or len(values)>500 or any(not isinstance(k,str) or not k for k in values):
            raise ValueError("Invalid cache batch")
        if type(ttl) is not int or not 1<=ttl<=31536000:
            raise ValueError("Invalid TTL")
        encoded={self.prefix+key:json.dumps(value,allow_nan=False) for key,value in values.items()}
        if not encoded:return 0
        with self.client.pipeline(transaction=True) as pipe:
            for key,value in encoded.items():pipe.set(key,value,ex=ttl)
            pipe.execute()
        return len(encoded)

    def get_many(self,keys,default=None):
        """Read selected keys in one Redis MGET operation."""
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid cache key selection")
        if not keys:return {}
        values=self.client.mget([self.prefix+key for key in keys])
        return {key:default if value is None else json.loads(value) for key,value in zip(keys,values,strict=True)}

    def forget_many(self,keys):
        """Delete selected cache keys in one Redis operation."""
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid cache key selection")
        if not keys:return 0
        return self.client.delete(*(self.prefix+key for key in keys))

    def _selection(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid cache selection")
        return tuple(keys)

    def replace(self,key,value,*,ttl=None):
        """Atomically replace an existing key and optionally reset expiration."""
        if not isinstance(key,str) or not key:raise ValueError("Invalid key")
        if ttl is not None and (type(ttl) is not int or not 1<=ttl<=31536000):
            raise ValueError("Invalid TTL")
        options={"keepttl":True} if ttl is None else {"ex":ttl}
        return bool(self.client.set(self.prefix+key,json.dumps(value,allow_nan=False),xx=True,**options))

    def put_forever(self,key,value):
        if not isinstance(key,str) or not key:raise ValueError("Invalid key")
        return bool(self.client.set(self.prefix+key,json.dumps(value,allow_nan=False)))

    def persist(self,key):
        if not isinstance(key,str) or not key:raise ValueError("Invalid key")
        return bool(self.client.persist(self.prefix+key))

    def has_many(self,keys):
        keys=self._selection(keys)
        if not keys:return {}
        with self.client.pipeline(transaction=True) as pipe:
            for key in keys:pipe.exists(self.prefix+key)
            return dict(zip(keys,map(bool,pipe.execute()),strict=True))

    def touch_many(self,keys,ttl=60):
        keys=self._selection(keys)
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        if not keys:return 0
        with self.client.pipeline(transaction=True) as pipe:
            for key in keys:pipe.expire(self.prefix+key,ttl)
            return sum(bool(result) for result in pipe.execute())

    @observed('cache','forget',also_redis=True)
    def forget(self,key):
        self._selection([key])
        self.client.delete(self.prefix+key)

    def add_forever(self,key,value):
        self._selection([key])
        return bool(self.client.set(self.prefix+key,json.dumps(value,allow_nan=False),nx=True))

    def get_or_fail(self,key):
        self._selection([key])
        raw=self.client.get(self.prefix+key)
        if raw is None:
            raise KeyError(key)
        return json.loads(raw)

    def put_many_forever(self,values):
        if not isinstance(values,dict):
            raise ValueError("Invalid batch")
        keys=self._selection(list(values))
        if not keys:
            return 0
        encoded={self.prefix+k:json.dumps(values[k],allow_nan=False) for k in keys}
        self.client.mset(encoded)
        return len(keys)

    def ttl_many(self,keys):
        keys=self._selection(keys)
        if not keys:
            return {}
        with self.client.pipeline(transaction=True) as pipe:
            for k in keys:
                pipe.pttl(self.prefix+k)
            return {k:None if v==-2 else float("inf") if v==-1 else v/1000 for k,v in zip(keys,pipe.execute(),strict=True)}

    def persist_many(self,keys):
        keys=self._selection(keys)
        if not keys:
            return 0
        with self.client.pipeline(transaction=True) as pipe:
            for k in keys:
                pipe.persist(self.prefix+k)
            return sum(bool(v) for v in pipe.execute())

    def present_keys(self,keys):
        return tuple(k for k,v in self.has_many(keys).items() if v)

    def missing_keys(self,keys):
        return tuple(k for k,v in self.has_many(keys).items() if not v)

    def pull_many(self,keys,default=None):
        keys=self._selection(keys)
        if not keys:
            return {}
        with self.client.pipeline(transaction=True) as pipe:
            for k in keys:
                pipe.getdel(self.prefix+k)
            return {k:default if v is None else json.loads(v) for k,v in zip(keys,pipe.execute(),strict=True)}

    def swap(self,key,value,*,ttl=60):
        self._selection([key])
        if type(ttl) is not int or not 1<=ttl<=31536000:
            raise ValueError("Invalid TTL")
        raw=self.client.set(self.prefix+key,json.dumps(value,allow_nan=False),ex=ttl,get=True)
        return None if raw is None else json.loads(raw)

    def compare_and_swap(self,key,expected,value):
        from redis.exceptions import WatchError
        self._selection([key])
        target=self.prefix+key
        encoded=json.dumps(value,allow_nan=False)
        for _ in range(5):
            with self.client.pipeline() as pipe:
                try:
                    pipe.watch(target)
                    raw=pipe.get(target)
                    if raw is None:
                        return False
                    current=json.loads(raw)
                    if type(current) is not type(expected) or current!=expected:
                        return False
                    pipe.multi()
                    pipe.set(target,encoded,xx=True,keepttl=True)
                    return bool(pipe.execute()[0])
                except WatchError:
                    continue
        raise RuntimeError("Redis compare-and-swap contention")


    def compare_and_delete_many(self, expected):
        """Delete the entire selected batch only if all JSON values match."""
        from redis.exceptions import WatchError
        if not isinstance(expected, dict) or not expected:
            raise ValueError("Invalid cache selection")
        keys = self._selection(list(expected))
        targets = [self.prefix + key for key in keys]
        for _ in range(5):
            with self.client.pipeline() as pipe:
                try:
                    pipe.watch(*targets)
                    values = pipe.mget(targets)
                    for key, raw in zip(keys, values, strict=True):
                        if raw is None:
                            return False
                        current = json.loads(raw)
                        if type(current) is not type(expected[key]) or current != expected[key]:
                            return False
                    pipe.multi()
                    pipe.delete(*targets)
                    return pipe.execute()[0] == len(targets)
                except WatchError:
                    continue
        raise RuntimeError("Redis conditional deletion contention")



class Events:
    def __init__(self): self._listeners=defaultdict(list)
    @staticmethod
    def _valid_listener(listener):
        from inspect import iscoroutinefunction,isasyncgenfunction,isgeneratorfunction
        return callable(listener) and not any(
            check(candidate)
            for candidate in (listener,getattr(listener,"__call__",None))
            for check in (iscoroutinefunction,isasyncgenfunction,isgeneratorfunction))
    def listen(self,event,listener):
        if not isinstance(event,str) or not event.strip() or not self._valid_listener(listener):
            raise ValueError("Expected event name and synchronous listener")
        self._listeners[event].append(listener)
    def forget(self,event,listener=None):
        """Remove an event's listeners or one exact callable registration."""
        if listener is None:return len(self._listeners.pop(event,()))
        current=self._listeners.get(event,[])
        remaining=[fn for fn in current if fn is not listener]
        removed=len(current)-len(remaining)
        if remaining:self._listeners[event]=remaining
        else:self._listeners.pop(event,None)
        return removed

    def event_names(self):
        return tuple(name for name,callbacks in self._listeners.items() if callbacks)

    def listener_count(self,event):
        return len(self._listeners.get(event,()))

    def has_listeners(self,event):
        return self.listener_count(event)>0

    def listen_once(self,event,listener):
        from inspect import iscoroutinefunction,isasyncgenfunction
        from threading import Lock
        if not self._valid_listener(listener):raise ValueError("Expected synchronous listener")
        lock=Lock()
        fired=False
        def wrapper(payload):
            nonlocal fired
            with lock:
                if fired:return None
                fired=True
                self.forget(event,wrapper)
            from .orm_tools import sync_call
            return sync_call(listener,payload)
        self.listen(event,wrapper)
        return wrapper

    def dispatch_until(self,event,payload=None):
        """Stop at the first non-None result."""
        from .orm_tools import sync_call
        for fn in self.listeners(event):
            result=sync_call(fn,payload)
            if result is not None:return result
        return None

    def dispatch(self,event,payload=None):
        from .orm_tools import sync_call
        return [sync_call(fn,payload) for fn in self.listeners(event)]
    def listen_if_missing(self,event,listener):
        if any(fn is listener for fn in self._listeners.get(event,())): return False
        self.listen(event,listener)
        return True

    def listeners(self,event):
        return tuple(self._listeners.get(event,()))

    def listener_catalog(self):
        return {name:len(callbacks) for name,callbacks in self._listeners.items() if callbacks}

    def selected_listener_counts(self, names):
        """Return counts in selection order, including unregistered events."""
        if not isinstance(names, (list, tuple)) or len(names) > 100:
            raise ValueError("Invalid event selection")
        names = tuple(names)
        if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid event selection")
        return {name: len(self.listeners(name)) for name in names}

    def total_listener_count(self):
        return sum(map(len,self._listeners.values()))

    def forget_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names): raise ValueError('Invalid event selection')
        return sum(self.forget(name) for name in names)

    def clear(self):
        count=self.total_listener_count()
        self._listeners.clear()
        return count

    def dispatch_if(self,condition,event,payload=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.dispatch(event,payload) if condition else []

    def dispatch_many(self,items):
        if not isinstance(items,(tuple,list)) or not 1<=len(items)<=100: raise ValueError('Invalid event batch')
        if any(not isinstance(item,(tuple,list)) or len(item)!=2 or not isinstance(item[0],str) or not item[0].strip() for item in items): raise ValueError('Invalid event item')
        prepared=tuple((event,payload) for event,payload in items)
        return [self.dispatch(event,payload) for event,payload in prepared]

    def dispatch_settled(self,event,payload=None):
        from .orm_tools import sync_call
        results=[]; errors={}
        for index,fn in enumerate(self.listeners(event)):
            try: results.append((index,sync_call(fn,payload)))
            except Exception as exc: errors[index]=exc
        return {'results':results,'errors':errors}

    def dispatch_while(self,event,payload=None,*,predicate):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected predicate')
        results=[]
        for fn in self.listeners(event):
            value=sync_call(fn,payload)
            results.append(value)
            if sync_call(predicate,value) is not True: break
        return results

    def prepend_listener(self, event, listener):
        self.listen(event, listener)
        self._listeners[event].insert(0, self._listeners[event].pop())
        return listener

    def listen_many(self, event, listeners):
        from inspect import iscoroutinefunction,isasyncgenfunction
        if not isinstance(listeners, (tuple, list)) or not 1 <= len(listeners) <= 100 or any(not self._valid_listener(fn) for fn in listeners):
            raise ValueError("Invalid listener batch")
        for listener in listeners:
            self.listen(event, listener)
        return len(listeners)

    def subscribe(self, event, listener):
        from contextlib import contextmanager
        from inspect import iscoroutinefunction,isasyncgenfunction
        @contextmanager
        def registered():
            if not self._valid_listener(listener):
                raise TypeError("Expected synchronous listener")
            def wrapper(payload):
                from .orm_tools import sync_call
                return sync_call(listener, payload)
            self.listen(event, wrapper)
            try:
                yield wrapper
            finally:
                self.forget(event, wrapper)
        return registered()

    def dispatch_filtered(self, event, payload=None, *, predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        return [sync_call(fn, payload) for fn in self.listeners(event) if sync_call(predicate, fn) is True]

    def dispatch_reduce(self, event, payload, reducer, initial):
        from .orm_tools import sync_call
        if not callable(reducer):
            raise TypeError("Expected reducer")
        result = initial
        for listener in self.listeners(event):
            result = sync_call(reducer, result, sync_call(listener, payload))
        return result

    def dispatch_until_false(self, event, payload=None):
        from .orm_tools import sync_call
        for listener in self.listeners(event):
            if sync_call(listener, payload) is False:
                return False
        return True

    def event_names_under(self, prefix):
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("Invalid event prefix")
        return tuple(name for name in self.event_names() if name.startswith(prefix))

    def dispatch_required(self, event, payload=None):
        from .orm_tools import sync_call
        listeners = self.listeners(event)
        if not listeners:
            raise LookupError("No listeners registered")
        return [sync_call(fn, payload) for fn in listeners]

    def listen_when(self, event, predicate, listener):
        from .orm_tools import sync_call
        if not self._valid_listener(predicate) or not self._valid_listener(listener):
            raise TypeError("Expected synchronous callbacks")
        def wrapped(payload):
            if sync_call(predicate, payload) is True:
                return sync_call(listener, payload)
            return None
        self.listen(event, wrapped)
        return wrapped

    def forget_listener(self, listener):
        if not callable(listener):
            raise TypeError("Expected listener")
        return sum(self.forget(event, listener) for event in self.event_names())


    def dispatch_many_settled(self, items):
        """Dispatch a validated batch, preserving individual listener failures."""
        if not isinstance(items, (list, tuple)) or not 1 <= len(items) <= 100:
            raise ValueError("Invalid event batch")
        if any(not isinstance(item, (list, tuple)) or len(item) != 2
               or not isinstance(item[0], str) or not item[0].strip() for item in items):
            raise ValueError("Invalid event item")
        return tuple({"event": event, **self.dispatch_settled(event, payload)}
                     for event, payload in items)



    def unique_listeners(self, names):
        """Return each listener once, in first-seen event and registration order."""
        if not isinstance(names, (list, tuple)) or len(names) > 100:
            raise ValueError("Invalid event selection")
        names = tuple(names)
        if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid event selection")
        seen = set()
        result = []
        for name in names:
            for listener in self.listeners(name):
                identity = id(listener)
                if identity not in seen:
                    seen.add(identity)
                    result.append(listener)
        return tuple(result)

    def common_listeners(self, names):
        """Find exact listener objects registered for every selected event."""
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 100 or any(
                not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid event selection")
        snapshots = [self.listeners(name) for name in names]
        common = set(map(id, snapshots[0]))
        for callbacks in snapshots[1:]:
            common.intersection_update(map(id, callbacks))
        result = []
        for callback in snapshots[0]:
            if id(callback) in common:
                result.append(callback)
                common.remove(id(callback))
        return tuple(result)



class Gate:
    def __init__(self):
        from contextvars import ContextVar
        self._rules={}
        self._evaluating=ContextVar("gate_evaluating",default=())
    def define(self,ability,callback):
        if not isinstance(ability,str) or not 1<=len(ability)<=150 or not ability.strip() or any(ord(c)<32 or ord(c)==127 for c in ability) or not callable(callback):
            raise ValueError("Invalid gate registration")
        self._rules[ability]=callback
    def allows(self,ability,user,*args):
        if ability not in self._rules:return False
        from inspect import isawaitable,iscoroutine,isgenerator,isasyncgen
        active=self._evaluating.get()
        if ability in active:
            raise RuntimeError("Cyclic gate evaluation")
        token=self._evaluating.set((*active,ability))
        try:
            decision=self._rules[ability](user,*args)
            if isawaitable(decision):
                if iscoroutine(decision):decision.close()
                raise TypeError("Gate callbacks must be synchronous")
            if isgenerator(decision):
                decision.close()
                raise TypeError("Gate callbacks must return completed results")
            if isasyncgen(decision):raise TypeError("Gate callbacks must return completed results")
            return decision is True
        finally:
            self._evaluating.reset(token)
    def allows_all(self,abilities,user,*args):
        """Authorize only when every explicitly selected ability is granted."""
        if not isinstance(abilities,(list,tuple)) or not abilities or len(abilities)>100 or any(not isinstance(a,str) or not a for a in abilities):
            raise ValueError("Invalid ability selection")
        selected=tuple(abilities)
        return all(self.allows(ability,user,*args) for ability in selected)

    def allows_any(self,abilities,user,*args):
        """Authorize when at least one explicitly selected ability is granted."""
        if not isinstance(abilities,(list,tuple)) or not abilities or len(abilities)>100 or any(not isinstance(a,str) or not a for a in abilities):
            raise ValueError("Invalid ability selection")
        selected=tuple(abilities)
        return any(self.allows(ability,user,*args) for ability in selected)

    def authorize(self,ability,user,*args):
        if not self.allows(ability,user,*args): raise HTTPException(403,'Forbidden')
    def defined(self,ability):
        return isinstance(ability,str) and ability in self._rules

    def abilities(self):
        return tuple(self._rules)

    def forget(self,ability):
        return self._rules.pop(ability,None) is not None

    def define_if(self,ability,callback):
        if self.defined(ability): return False
        self.define(ability,callback)
        return True

    def denies(self,ability,user,*args):
        return not self.allows(ability,user,*args)

    def allows_none(self,abilities,user,*args):
        return not self.allows_any(abilities,user,*args)

    def decisions(self,abilities,user,*args):
        if not isinstance(abilities,(list,tuple)) or not 1<=len(abilities)<=100 or any(not isinstance(a,str) or not a for a in abilities) or len(set(abilities))!=len(abilities): raise ValueError('Invalid ability selection')
        return {a:self.allows(a,user,*args) for a in abilities}

    def contextual_decisions(self,requests,user):
        """Evaluate selected abilities with independent positional arguments."""
        from collections.abc import Mapping
        if not isinstance(requests,Mapping) or not 1<=len(requests)<=100:
            raise ValueError("Invalid ability selection")
        entries=tuple(requests.items())
        if any(not isinstance(name,str) or not 1<=len(name)<=150 or not name.strip() or
               any(ord(ch)<32 or ord(ch)==127 for ch in name) or
               not isinstance(args,(list,tuple)) or len(args)>32 for name,args in entries):
            raise ValueError("Invalid contextual ability selection")
        if len({name for name,_ in entries})!=len(entries):raise ValueError("Duplicate ability")
        prepared=tuple((name,tuple(args)) for name,args in entries)
        return {name:self.allows(name,user,*args) for name,args in prepared}

    def authorize_contextual_threshold(self,requests,user,*,minimum):
        """Require at least a trusted caller-selected number of contextual grants."""
        from collections.abc import Mapping
        if not isinstance(requests,Mapping) or type(minimum) is not int or not 1<=minimum<=len(requests)<=100:
            raise ValueError("Invalid authorization threshold")
        decisions=self.contextual_decisions(requests,user)
        if sum(decision is True for decision in decisions.values())<minimum:
            raise HTTPException(403,"Forbidden")
        return decisions

    def authorize_contextual(self,requests,user,*,mode="all"):
        """Require all or at least one contextual ability to be granted."""
        if mode not in ("all","any"):raise ValueError("Invalid authorization mode")
        decisions=self.contextual_decisions(requests,user)
        allowed=all(decisions.values()) if mode=="all" else any(decisions.values())
        if not allowed:raise HTTPException(403,"Forbidden")
        return decisions

    def allowed_abilities(self,abilities,user,*args):
        return tuple(a for a,allowed in self.decisions(abilities,user,*args).items() if allowed)

    def denied_abilities(self,abilities,user,*args):
        return tuple(a for a,allowed in self.decisions(abilities,user,*args).items() if not allowed)

    def authorize_any(self,abilities,user,*args):
        if not self.allows_any(abilities,user,*args): raise HTTPException(403,'Forbidden')


    def define_many(self,rules):
        from collections.abc import Mapping
        if not isinstance(rules,Mapping) or len(rules)>100 or any(not isinstance(n,str) or not 1<=len(n)<=150 or not n.strip() or any(ord(c)<32 or ord(c)==127 for c in n) or not callable(fn) for n,fn in rules.items()):
            raise ValueError("Invalid gate registration")
        self._rules.update(rules)
        return self

    def require_defined(self,abilities):
        if not isinstance(abilities,(list,tuple)) or not 1<=len(abilities)<=100 or any(not isinstance(a,str) or not a for a in abilities) or len(set(abilities))!=len(abilities):
            raise ValueError("Invalid ability selection")
        if any(not self.defined(a) for a in abilities):
            raise LookupError("Undefined ability")
        return tuple(abilities)

    def define_all_of(self,ability,abilities):
        names=self.require_defined(abilities)
        if ability in names or self.defined(ability):
            raise ValueError("Composite ability must be new")
        self.define(ability,lambda user,*args:self.allows_all(names,user,*args))
        return self

    def define_any_of(self,ability,abilities):
        names=self.require_defined(abilities)
        if ability in names or self.defined(ability):
            raise ValueError("Composite ability must be new")
        self.define(ability,lambda user,*args:self.allows_any(names,user,*args))
        return self

    def define_alias(self,ability,target):
        self.require_defined([target])
        if ability==target or self.defined(ability):
            raise ValueError("Alias must be new")
        self.define(ability,lambda user,*args:self.allows(target,user,*args))
        return self

    def authorize_all(self,abilities,user,*args):
        if not self.allows_all(abilities,user,*args):
            raise HTTPException(403,"Forbidden")
        return True

    def execute_authorized(self,ability,user,callback,*args):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        self.authorize(ability,user,*args)
        return sync_call(callback)

    def resource_decision_report(self, ability, user, resources):
        """Return ordered resource decisions and grant counts from one evaluation."""
        if not isinstance(ability, str) or not ability.strip():
            raise ValueError("Invalid ability")
        if not isinstance(resources, (list, tuple)) or len(resources) > 100:
            raise ValueError("Invalid resource selection")
        snapshot = tuple(resources)
        decisions = self.decisions_for_resources(ability, user, snapshot)
        granted = sum(decisions)
        return {"decisions": tuple(zip(snapshot, decisions)),
                "granted": granted, "denied": len(snapshot) - granted}

    def decisions_for_resources(self,ability,user,resources):
        if not isinstance(resources,(tuple,list)) or len(resources)>100:
            raise ValueError("Invalid resources")
        return tuple(self.allows(ability,user,resource) for resource in resources)

    def filter_authorized(self,ability,user,resources):
        decisions=self.decisions_for_resources(ability,user,resources)
        return tuple(resource for resource,allowed in zip(resources,decisions) if allowed)

    def forget_many(self,abilities):
        if not isinstance(abilities,(tuple,list)) or len(abilities)>100 or any(not isinstance(a,str) or not a for a in abilities) or len(set(abilities))!=len(abilities):
            raise ValueError("Invalid ability selection")
        return tuple(a for a in abilities if self.forget(a))


    def allows_resource_threshold(self, ability, user, resources, *, minimum):
        """Evaluate a bounded resource selection once against a grant threshold."""
        if not isinstance(ability, str) or not ability.strip():
            raise ValueError("Invalid ability")
        if not isinstance(resources, (list, tuple)) or len(resources) > 100:
            raise ValueError("Invalid resource selection")
        snapshot = tuple(resources)
        if type(minimum) is not int or not 1 <= minimum <= len(snapshot):
            raise ValueError("Invalid resource threshold")
        decisions = self.decisions_for_resources(ability, user, snapshot)
        return sum(decisions) >= minimum

    def partition_resources(self, ability, user, resources):
        """Evaluate each resource once and retain original order in both partitions."""
        if not isinstance(ability, str) or not ability:
            raise ValueError("Invalid ability")
        if not isinstance(resources, (list, tuple)) or len(resources) > 100:
            raise ValueError("Invalid resource selection")
        snapshot = tuple(resources)
        decisions = self.decisions_for_resources(ability, user, snapshot)
        return {
            "allowed": tuple(item for item, decision in zip(snapshot, decisions) if decision),
            "denied": tuple(item for item, decision in zip(snapshot, decisions) if not decision),
        }



class RateLimiter:
    def __init__(self,limit,seconds,max_keys=10000):
        import math
        if type(limit) is not int or limit < 1:
            raise ValueError("Invalid permit limit")
        if type(seconds) not in (int,float) or seconds <= 0:
            raise ValueError("Invalid rate limit window")
        try:finite=math.isfinite(seconds)
        except OverflowError:finite=False
        if not finite:raise ValueError("Invalid rate limit window")
        if type(max_keys) is not int or max_keys < 1:
            raise ValueError("Invalid key capacity")
        self.limit=limit; self.seconds=seconds; self.max_keys=max_keys
        self.hits={}; self.lock=threading.Lock()
    def clear(self,key):
        """Remove a trusted caller's rate-limit history for one key."""
        with self.lock:
            return self.hits.pop(key,None) is not None

    def remaining(self,key):
        """Return available permits without recording a request."""
        with self.lock:
            now=time.monotonic()
            queue=self.hits.get(key)
            if queue is None:
                if len(self.hits)>=self.max_keys and all(q and q[-1]>now-self.seconds for q in self.hits.values()):
                    return 0
                return max(0,self.limit)
            while queue and queue[0]<=now-self.seconds:queue.popleft()
            return max(0,self.limit-len(queue))

    def allow(self,key):
        with self.lock:
            now=time.monotonic()
            if key not in self.hits and len(self.hits)>=self.max_keys:
                self.hits={k:v for k,v in self.hits.items() if v and v[-1]>now-self.seconds}
                if len(self.hits)>=self.max_keys: return False
            q=self.hits.setdefault(key,deque())
            while q and q[0]<=now-self.seconds: q.popleft()
            if len(q)>=self.limit: return False
            q.append(now); return True
    def attempts(self,key):
        with self.lock:
            now=time.monotonic()
            q=self.hits.get(key)
            if q is None: return 0
            while q and q[0]<=now-self.seconds: q.popleft()
            return len(q)

    def too_many_attempts(self,key):
        return self.remaining(key)==0

    def retry_after(self,key):
        import math
        with self.lock:
            now=time.monotonic()
            q=self.hits.get(key)
            if q:
                while q and q[0]<=now-self.seconds: q.popleft()
                if len(q)>=self.limit: return max(0,math.ceil(q[0]+self.seconds-now))
            if q is None and len(self.hits)>=self.max_keys and all(v and v[-1]>now-self.seconds for v in self.hits.values()):
                return max(1,math.ceil(min(v[-1] for v in self.hits.values())+self.seconds-now))
            return 0

    def allow_many(self,key,count):
        if type(count) is not int or not 1<=count<=10000: raise ValueError('Invalid permit count')
        with self.lock:
            now=time.monotonic()
            q=self.hits.get(key)
            if q is None:
                if count>self.limit: return False
                if len(self.hits)>=self.max_keys:
                    self.hits={k:v for k,v in self.hits.items() if v and v[-1]>now-self.seconds}
                    if len(self.hits)>=self.max_keys: return False
                q=self.hits.setdefault(key,deque())
            while q and q[0]<=now-self.seconds: q.popleft()
            if len(q)+count>self.limit: return False
            q.extend([now]*count)
            return True

    @staticmethod
    def _batch_keys(keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500:raise ValueError('Invalid key selection')
        keys=tuple(keys)
        try:unique=len(set(keys))
        except TypeError:raise ValueError('Invalid key selection') from None
        if unique!=len(keys):raise ValueError('Invalid key selection')
        return keys

    def clear_many(self,keys):
        keys=self._batch_keys(keys)
        with self.lock: return sum(self.hits.pop(k,None) is not None for k in keys)

    def prune(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid prune limit')
        with self.lock:
            from itertools import islice
            now=time.monotonic()
            stale=list(islice((k for k,q in self.hits.items() if not q or q[-1]<=now-self.seconds),limit))
            for key in stale: del self.hits[key]
            return len(stale)

    def active_key_count(self):
        with self.lock:
            now=time.monotonic()
            return sum(bool(q) and q[-1]>now-self.seconds for q in self.hits.values())

    def remaining_many(self,keys):
        keys=self._batch_keys(keys)
        with self.lock:
            now=time.monotonic()
            active=sum(bool(q) and q[-1]>now-self.seconds for q in self.hits.values())
            return {k:max(0,self.limit-sum(t>now-self.seconds for t in self.hits[k])) if k in self.hits else (0 if active>=self.max_keys else max(0,self.limit)) for k in keys}

    def reset_all(self):
        with self.lock:
            count=len(self.hits)
            self.hits.clear()
            return count

    def attempt(self,key,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        if not self.allow(key): return False,None
        return True,sync_call(callback)


    @staticmethod
    def _permit_selection(permits):
        if not isinstance(permits,dict) or not 1<=len(permits)<=500 or any(not isinstance(k,str) or not k or type(v) is not int or not 1<=v<=10000 for k,v in permits.items()):
            raise ValueError("Invalid permit mapping")
        return dict(permits)

    def can_allow_many_keys(self,permits):
        """Check a complete batch without consuming permits or modifying history."""
        permits=self._permit_selection(permits)
        with self.lock:
            cutoff=time.monotonic()-self.seconds
            active={k for k,q in self.hits.items() if q and q[-1]>cutoff}
            if len(active | permits.keys())>self.max_keys:return False
            return all(sum(t>cutoff for t in self.hits.get(k,()))+n<=self.limit for k,n in permits.items())

    def retry_after_many_keys(self,permits):
        """Seconds until a complete batch may fit; None if it exceeds capacity."""
        import math
        permits=self._permit_selection(permits)
        if len(permits)>self.max_keys or any(n>self.limit for n in permits.values()):return None
        with self.lock:
            now=time.monotonic()
            cutoff=now-self.seconds
            live={k:[t for t in q if t>cutoff] for k,q in self.hits.items() if q and q[-1]>cutoff}
            delay=0
            for key,count in permits.items():
                history=live.get(key,[])
                excess=len(history)+count-self.limit
                if excess>0:delay=max(delay,history[excess-1]+self.seconds-now)
            other=sorted(q[-1]+self.seconds-now for k,q in live.items() if k not in permits)
            excess=len(other)+len(permits)-self.max_keys
            if excess>0:delay=max(delay,other[excess-1])
            return max(0,math.ceil(delay))

    def permit_many_keys(self, permits):
        permits=self._permit_selection(permits)
        with self.lock:
            now=time.monotonic()
            cutoff=now-self.seconds
            live={k:deque(t for t in q if t>cutoff) for k,q in self.hits.items() if q and q[-1]>cutoff}
            if len(live.keys() | permits.keys())>self.max_keys or any(len(live.get(k,()))+n>self.limit for k,n in permits.items()):
                return False
            for k,n in permits.items():
                live.setdefault(k,deque()).extend([now]*n)
            self.hits=live
            return True

    def allow_all_keys(self, keys):
        if not isinstance(keys,(tuple,list)) or not keys or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid key selection")
        return self.permit_many_keys(dict.fromkeys(keys,1))

    def attempt_many_keys(self, permits, callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        if not self.permit_many_keys(permits):
            return False,None
        return True,sync_call(callback)

    def can_allow(self, key, count=1):
        if type(count) is not int or not 1<=count<=10000:
            raise ValueError("Invalid count")
        return self.remaining(key)>=count

    def saturated_keys(self, *, limit=500):
        from itertools import islice
        if type(limit) is not int or not 1<=limit<=10000:
            raise ValueError("Invalid limit")
        with self.lock:
            cutoff=time.monotonic()-self.seconds
            return tuple(islice((k for k,q in self.hits.items() if sum(t>cutoff for t in q)>=self.limit),limit))

    def attempt_counts(self, keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or len(set(keys))!=len(keys):
            raise ValueError("Invalid key selection")
        with self.lock:
            cutoff=time.monotonic()-self.seconds
            return {k:sum(t>cutoff for t in self.hits.get(k,())) for k in keys}

    def remaining_capacity(self):
        with self.lock:
            cutoff=time.monotonic()-self.seconds
            active=sum(bool(q) and q[-1]>cutoff for q in self.hits.values())
            return max(0,self.max_keys-active)

    def next_permit_delay(self, key, count=1):
        import math
        if type(count) is not int or not 1<=count<=10000:
            raise ValueError("Invalid count")
        if count>self.limit:
            return None
        with self.lock:
            now=time.monotonic()
            cutoff=now-self.seconds
            live=[t for t in self.hits.get(key,()) if t>cutoff]
            excess=len(live)+count-self.limit
            if excess>0:
                return max(0,math.ceil(live[excess-1]+self.seconds-now))
            if not live:
                active=[q[-1] for q in self.hits.values() if q and q[-1]>cutoff]
                if len(active)>=self.max_keys:
                    return max(0,math.ceil(min(active)+self.seconds-now))
            return 0

    def utilization(self, key):
        if self.limit<=0:
            return 1.0
        return min(1.0,self.attempts(key)/self.limit)

    def capacity_report(self):
        with self.lock:
            cutoff=time.monotonic()-self.seconds
            counts=[sum(t>cutoff for t in q) for q in self.hits.values()]
            active=sum(c>0 for c in counts)
            return {"active_keys":active,"available_keys":max(0,self.max_keys-active),"recorded_attempts":sum(counts),"saturated_keys":sum(c>=self.limit for c in counts if c)}


    def inspect_keys(self, keys):
        """Return live attempt counts and remaining permits without mutating history."""
        if not isinstance(keys, (list, tuple)) or len(keys) > 500:
            raise ValueError("Invalid key selection")
        keys = tuple(keys)
        if any(not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Invalid key selection")
        with self.lock:
            cutoff = time.monotonic() - self.seconds
            active = {key for key, queue in self.hits.items() if queue and queue[-1] > cutoff}
            result = {}
            for key in keys:
                attempts = sum(t > cutoff for t in self.hits.get(key, ()))
                remaining = max(0, self.limit - attempts)
                if key not in active and len(active) >= self.max_keys:
                    remaining = 0
                result[key] = {"attempts": attempts, "remaining": remaining}
            return result

    def preview_permits(self, permits):
        """Report whether an atomic permit batch would fit at the current instant."""
        if not isinstance(permits, dict) or not 1 <= len(permits) <= 500 or any(
                not isinstance(key, str) or not key or type(count) is not int
                or not 1 <= count <= 10000 for key, count in permits.items()):
            raise ValueError("Invalid permit mapping")
        with self.lock:
            cutoff = time.monotonic() - self.seconds
            live = {key: sum(t > cutoff for t in queue) for key, queue in self.hits.items()
                    if queue and queue[-1] > cutoff}
            remaining = {key: max(0, self.limit - live.get(key, 0)) for key in permits}
            denied = tuple(key for key, count in permits.items() if count > remaining[key])
            capacity_exceeded = len(live.keys() | permits.keys()) > self.max_keys
            return {"allowed": not denied and not capacity_exceeded,
                    "denied_keys": denied, "capacity_exceeded": capacity_exceeded,
                    "remaining": remaining}



class Scheduler:
    def __init__(self): self.jobs=[]

    @staticmethod
    def _valid_clock(value):
        import math
        if type(value) not in (int,float) or value<0:return False
        try:return math.isfinite(value)
        except OverflowError:return False

    def every(self,seconds,callback):
        import math
        if type(seconds) not in (int,float) or not 0<seconds<=31536000 or not math.isfinite(seconds) or not callable(callback):
            raise ValueError("Invalid schedule interval or callback")
        self.jobs.append([seconds,callback,0]); return callback
    def tick(self,now=None):
        import math
        now=time.monotonic() if now is None else now
        if not self._valid_clock(now):
            raise ValueError("Invalid clock")
        # Callbacks may register or remove jobs. New jobs belong to the next tick.
        for job in tuple(self.jobs):
            if any(current is job for current in self.jobs) and now>=job[2]:
                due=now+job[0]
                if not self._valid_clock(due):raise ValueError("Invalid due time")
                job[2]=due
                run_scheduled(self,job[1])
    def work(self):
        while True: self.tick(); time.sleep(1)
    def scheduled(self,callback):
        return any(job[1] is callback for job in self.jobs)

    def count(self):
        return len(self.jobs)

    def intervals(self,callback):
        return tuple(job[0] for job in self.jobs if job[1] is callback)

    def forget(self,callback):
        before=len(self.jobs)
        self.jobs[:]=[job for job in self.jobs if job[1] is not callback]
        return before-len(self.jobs)

    def clear(self):
        count=len(self.jobs)
        self.jobs.clear()
        return count

    def next_due(self):
        return min((job[2] for job in self.jobs),default=None)

    def due_count(self,now):
        return len(self.due_callbacks(now))

    def inventory(self):
        return tuple({'interval':job[0],'next_due':job[2]} for job in self.jobs)

    def reschedule(self,callback,seconds):
        import math
        if type(seconds) not in (int,float) or not 0<seconds<=31536000 or not math.isfinite(seconds): raise ValueError('Invalid interval')
        count=0
        for job in self.jobs:
            if job[1] is callback: job[0]=seconds; count+=1
        return count

    def defer(self,callback,until):
        import math
        if not self._valid_clock(until): raise ValueError('Invalid due time')
        count=0
        for job in self.jobs:
            if job[1] is callback: job[2]=until; count+=1
        return count

    def defer_many(self, entries):
        """Apply a bounded batch of callback deadlines after full validation."""
        if not isinstance(entries, (list, tuple)) or len(entries) > 100:
            raise ValueError("Invalid schedule batch")
        prepared = {}
        for pair in entries:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("Invalid schedule entry")
            callback, until = pair
            if not callable(callback) or not self._valid_clock(until) or id(callback) in prepared:
                raise ValueError("Invalid schedule entry")
            prepared[id(callback)] = (callback, until)
        counts = {identity: 0 for identity in prepared}
        for job in self.jobs:
            identity = id(job[1])
            if identity in prepared:
                job[2] = prepared[identity][1]
                counts[identity] += 1
        return tuple(counts.values())

    def every_minutes(self, minutes, callback):
        if type(minutes) not in (int, float):
            raise ValueError("Invalid minutes")
        return self.every(minutes * 60, callback)

    def every_hours(self, hours, callback):
        if type(hours) not in (int, float):
            raise ValueError("Invalid hours")
        return self.every(hours * 3600, callback)

    def every_days(self, days, callback):
        if type(days) not in (int, float):
            raise ValueError("Invalid days")
        return self.every(days * 86400, callback)

    def every_if_missing(self, seconds, callback):
        import math
        if type(seconds) not in (int,float) or not 0<seconds<=31536000 or not math.isfinite(seconds) or not callable(callback):
            raise ValueError("Invalid schedule interval or callback")
        if self.scheduled(callback):
            return False
        self.every(seconds, callback)
        return True

    def schedule_after(self, seconds, callback, *, now=None):
        import math
        now = time.monotonic() if now is None else now
        if not self._valid_clock(now):
            raise ValueError("Invalid clock")
        if type(seconds) not in (int,float) or not 0<seconds<=31536000:
            raise ValueError("Invalid schedule interval or callback")
        due=now+seconds
        if not self._valid_clock(due):raise ValueError("Invalid due time")
        self.every(seconds, callback)
        self.jobs[-1][2] = due
        return callback

    def delay_until(self, callback, *, now, seconds):
        import math
        if any(not self._valid_clock(v) for v in (now, seconds)):
            raise ValueError("Invalid delay")
        return self.defer(callback, now + seconds)

    def due_callbacks(self, now):
        import math
        if not self._valid_clock(now):
            raise ValueError("Invalid clock")
        return tuple(job[1] for job in self.jobs if job[2] <= now)

    def seconds_until_next(self, now):
        import math
        if not self._valid_clock(now):
            raise ValueError("Invalid clock")
        due = self.next_due()
        return None if due is None else max(0, due - now)

    def tick_bounded(self, *, now=None, maximum=100):
        import math
        now = time.monotonic() if now is None else now
        if not self._valid_clock(now) or type(maximum) is not int or not 1 <= maximum <= 10000:
            raise ValueError("Invalid execution budget")
        executed = 0
        for job in tuple(self.jobs):
            if executed >= maximum:
                break
            if any(current is job for current in self.jobs) and now >= job[2]:
                due=now+job[0]
                if not self._valid_clock(due):raise ValueError("Invalid due time")
                job[2]=due
                run_scheduled(self, job[1])
                executed += 1
        return executed

    def forget_all(self, callbacks):
        if not isinstance(callbacks, (tuple, list)) or len(callbacks) > 1000 or any(not callable(fn) for fn in callbacks):
            raise ValueError("Invalid callback selection")
        return sum(self.forget(callback) for callback in callbacks)


    def once_after(self, seconds, callback, *, now=None):
        """Schedule a callback once; remove its registration before invocation."""
        from inspect import iscoroutinefunction,isgeneratorfunction,isasyncgenfunction
        from .orm_tools import sync_call
        if not callable(callback) or iscoroutinefunction(callback) or isgeneratorfunction(callback) or isasyncgenfunction(callback):
            raise ValueError("Expected synchronous callback")
        def run_once():
            self.forget(run_once)
            return sync_call(callback)
        self.schedule_after(seconds, run_once, now=now)
        return run_once



class Views:
    def __init__(self,root): self.env=Environment(loader=FileSystemLoader(root),autoescape=select_autoescape(['html','xml']))
    def render(self,name,/,**data): return HTMLResponse(self.env.get_template(name).render(**data))
    def exists(self,name):
        from jinja2 import TemplateNotFound
        try: self.env.get_template(name)
        except TemplateNotFound: return False
        return True

    def render_text(self,name,/,**data):
        return self.env.get_template(name).render(**data)

    def render_first(self,names,**data):
        from jinja2 import TemplateNotFound
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=32 or any(not isinstance(name,str) or not name.strip() for name in names): raise ValueError('Invalid view selection')
        for name in names:
            if self.exists(name): return self.render(name,**data)
        raise TemplateNotFound(names[-1])

    def templates(self,*,extension=None):
        return tuple(sorted(name for name in self.env.list_templates() if extension is None or name.endswith(extension)))

    def render_many(self,names,**data):
        if not isinstance(names,(list,tuple)) or len(names)>32 or any(not isinstance(name,str) or not name.strip() for name in names) or len(set(names))!=len(names): raise ValueError('Invalid view selection')
        return {name:self.render_text(name,**data) for name in names}

    def render_many_bounded(self, names, *, max_bytes=1048576, **data):
        """Render selected templates under one cumulative UTF-8 output limit."""
        if type(max_bytes) is not int or not 0 <= max_bytes <= 16777216:
            raise ValueError("Invalid output budget")
        if not isinstance(names, (list, tuple)) or len(names) > 32 or any(
                not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid view selection")
        templates = [(name, self.env.get_template(name)) for name in names]
        result = {}
        for name, template in templates:
            parts = []
            generated = template.generate(**data)
            try:
                for part in generated:
                    max_bytes -= len(part.encode("utf-8"))
                    if max_bytes < 0:
                        raise ValueError("View output exceeds budget")
                    parts.append(part)
            finally:
                generated.close()
            result[name] = "".join(parts)
        return result

    def variables(self,name):
        from jinja2 import meta
        source,_,_=self.env.loader.get_source(self.env,name)
        return tuple(sorted(meta.find_undeclared_variables(self.env.parse(source))))

    def missing_variables(self,name,data):
        return tuple(k for k in self.variables(name) if k not in data and k not in self.env.globals)

    def render_strict(self,name,/,**data):
        from jinja2 import StrictUndefined
        return self.env.overlay(undefined=StrictUndefined).get_template(name).render(**data)

    def render_bounded(self,name,/,*,max_bytes=1048576,**data):
        if type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid output budget')
        parts=[];size=0
        generated=self.env.get_template(name).generate(**data)
        try:
            for part in generated:
                size+=len(part.encode('utf-8'))
                if size>max_bytes: raise ValueError('View output exceeds budget')
                parts.append(part)
            return HTMLResponse(''.join(parts))
        finally:generated.close()

    def render_private(self,name,/,**data):
        return HTMLResponse(self.render_text(name,**data),headers={'Cache-Control':'private, no-store'})

    def render_with_status(self, template, status_code, **data):
        if type(status_code) is not int or not 200 <= status_code <= 599 or status_code in (204, 205, 304):
            raise ValueError("Invalid HTML status")
        return HTMLResponse(self.env.get_template(template).render(**data), status_code=status_code)

    def render_with_headers(self, template, headers, **data):
        from collections.abc import Mapping
        if not isinstance(headers, Mapping) or len(headers) > 32:
            raise ValueError("Invalid headers")
        import re
        seen=set()
        for key, value in headers.items():
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,64}", key) or key.lower() in ("content-length", "transfer-encoding", "content-type") or not isinstance(value, str) or len(value) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in value):
                raise ValueError("Invalid response header")
            normalized=key.lower()
            if normalized in seen:raise ValueError("Duplicate response header")
            seen.add(normalized)
        return HTMLResponse(self.env.get_template(template).render(**data), headers=dict(headers))

    def render_fragment(self, template, block, **data):
        compiled = self.env.get_template(template)
        context = compiled.new_context(data)
        # Rendering the root populates inherited blocks and template variables.
        root=compiled.root_render_func(context)
        try:
            for _ in root:pass
        finally:root.close()
        if block not in context.blocks:
            raise KeyError(block)
        generated=context.blocks[block][0](context)
        try:return "".join(generated)
        finally:generated.close()

    def template_blocks(self, name):
        return tuple(sorted(self.env.get_template(name).blocks))

    def template_references(self, name):
        from jinja2 import meta
        source, _, _ = self.env.loader.get_source(self.env, name)
        return tuple(meta.find_referenced_templates(self.env.parse(source)))

    def templates_under(self, prefix):
        if not isinstance(prefix, str) or not prefix or any(p in ("", ".", "..") for p in prefix.rstrip("/").split("/")) or "\\" in prefix:
            raise ValueError("Invalid template prefix")
        return tuple(name for name in self.templates() if name.startswith(prefix.rstrip("/") + "/"))

    def missing_templates(self, names):
        if not isinstance(names, (list, tuple)) or len(names) > 100 or any(not isinstance(n, str) for n in names):
            raise ValueError("Invalid template selection")
        return tuple(name for name in names if not self.exists(name))

    def clear_template_cache(self):
        if self.env.cache is None:
            return 0
        count = len(self.env.cache)
        self.env.cache.clear()
        return count

    def render_chunks(self, template, *, max_bytes=1048576, **data):
        if type(max_bytes) is not int or not 1 <= max_bytes <= 16777216:
            raise ValueError("Invalid output budget")
        total = 0
        generated=self.env.get_template(template).generate(**data)
        try:
            for part in generated:
                chunk=part.encode("utf-8")
                total+=len(chunk)
                if total>max_bytes:
                    raise ValueError("View output exceeds budget")
                yield chunk
        finally:generated.close()

    def template_inventory(self, names):
        if not isinstance(names, (list, tuple)) or len(names) > 100 or any(not isinstance(name,str) or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid template selection")
        return {name: {"variables": self.variables(name), "blocks": self.template_blocks(name), "references": self.template_references(name)} for name in names}


    def dependency_report(self, name, *, maximum=100):
        """Inspect static dependencies without rendering; flag dynamic references."""
        from jinja2 import TemplateNotFound
        if not isinstance(name, str) or not name or type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid dependency inspection")
        pending = [name]
        seen = set()
        references = {}
        missing = []
        dynamic = []
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            if len(seen) >= maximum:
                raise ValueError("Template dependency budget exceeded")
            seen.add(current)
            try:
                refs = self.template_references(current)
            except TemplateNotFound:
                missing.append(current)
                continue
            static = tuple(dict.fromkeys(ref for ref in refs if ref is not None))
            references[current] = static
            if None in refs:
                dynamic.append(current)
            pending.extend(reversed(static))
        return {"references": references, "missing": tuple(missing),
                "dynamic": tuple(dynamic)}



class Mailer:
    def __init__(self,host,port=587,username=None,password=None,starttls=True): self.host=host; self.port=port; self.username=username; self.password=password; self.starttls=starttls
    def send(self,sender,to,subject,body):
        self.send_message(self.compose_text(sender,to,subject,body))

    def compose_text(self, sender, to, subject, body):
        message = EmailMessage()
        message["From"] = sender
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        return message

    def compose_html(self, sender, to, subject, *, text, html):
        message = self.compose_text(sender, to, subject, text)
        message.add_alternative(html, subtype="html")
        return message

    def add_attachment(self, message, data, filename, *, media_type='application/octet-stream'):
        import re
        if not isinstance(message, EmailMessage) or not isinstance(data, bytes) or len(data) > 10 * 1024 * 1024 or not isinstance(filename, str) or not 1 <= len(filename) <= 255 or any(c in "/\\\r\n\x00" or ord(c) < 32 or ord(c) == 127 for c in filename):
            raise ValueError("Invalid attachment")
        if not isinstance(media_type, str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+", media_type):
            raise ValueError("Invalid attachment media type")
        if len(list(message.iter_attachments())) >= 20:
            raise ValueError("Attachment count exceeded")
        main, sub = media_type.split("/")
        message.add_attachment(data, maintype=main, subtype=sub, filename=filename)
        return message

    def with_reply_to(self, message, address):
        if not isinstance(message, EmailMessage):
            raise TypeError("Expected email message")
        if "Reply-To" in message:
            message.replace_header("Reply-To", address)
        else:
            message["Reply-To"] = address
        return message

    def with_cc(self, message, addresses):
        if not isinstance(message, EmailMessage) or not isinstance(addresses, (tuple, list)) or not 1 <= len(addresses) <= 100 or any(not isinstance(a, str) or not a.strip() or any(ord(c)<32 or ord(c)==127 for c in a) for a in addresses):
            raise ValueError("Invalid CC")
        value = ", ".join(addresses)
        if "Cc" in message:
            message.replace_header("Cc", value)
        else:
            message["Cc"] = value
        return message

    def with_bcc(self, message, addresses):
        if not isinstance(message, EmailMessage) or not isinstance(addresses, (tuple, list)) or not 1 <= len(addresses) <= 100 or any(not isinstance(a, str) or not a.strip() or any(ord(c)<32 or ord(c)==127 for c in a) for a in addresses):
            raise ValueError("Invalid BCC")
        value = ", ".join(addresses)
        if "Bcc" in message:
            message.replace_header("Bcc", value)
        else:
            message["Bcc"] = value
        return message

    def envelope_recipients(self, message):
        from email.utils import getaddresses
        if not isinstance(message, EmailMessage):
            raise TypeError("Expected email message")
        rows = [str(value) for field in ("To", "Cc", "Bcc") for value in message.get_all(field, [])]
        return tuple(dict.fromkeys(address for _, address in getaddresses(rows) if address))

    def serialize_message(self, message, *, maximum_bytes=15 * 1024 * 1024):
        from copy import deepcopy
        from email.policy import SMTP
        if not isinstance(message, EmailMessage) or type(maximum_bytes) is not int or not 1 <= maximum_bytes <= 100 * 1024 * 1024:
            raise ValueError("Invalid message serialization")
        copy = deepcopy(message)
        del copy["Bcc"]
        del copy["Resent-Bcc"]
        raw = copy.as_bytes(policy=SMTP)
        if len(raw) > maximum_bytes:
            raise ValueError("Message exceeds byte budget")
        return raw

    @observed('mail','send')
    def send_message(self, message, *, maximum_bytes=15 * 1024 * 1024):
        import ssl
        self.serialize_message(message, maximum_bytes=maximum_bytes)
        recipients = self.envelope_recipients(message)
        if not recipients:
            raise ValueError("Missing recipients")
        with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
            if self.starttls:
                smtp.starttls(context=ssl.create_default_context())
            if self.username:
                smtp.login(self.username, self.password)
            return smtp.send_message(message, to_addrs=list(recipients))

    def send_html(self, sender, to, subject, *, text, html):
        return self.send_message(self.compose_html(sender, to, subject, text=text, html=html))

    def attachment_inventory(self, message, *, maximum_bytes=10 * 1024 * 1024):
        """Inspect attachment sizes and digests without exposing their content."""
        import hashlib
        if not isinstance(message, EmailMessage) or type(maximum_bytes) is not int or not 0 <= maximum_bytes <= 100 * 1024 * 1024:
            raise ValueError("Invalid attachment inspection")
        rows = []
        total = 0
        for part in message.walk():
            if part.get_content_disposition() != "attachment":
                continue
            if len(rows) >= 20 or part.is_multipart():
                raise ValueError("Unsupported attachment inventory")
            data = part.get_payload(decode=True)
            if not isinstance(data, bytes):
                raise ValueError("Invalid attachment payload")
            total += len(data)
            if total > maximum_bytes:
                raise ValueError("Attachment budget exceeded")
            rows.append({"filename": part.get_filename(), "media_type": part.get_content_type(),
                         "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        return tuple(rows)
