from collections import OrderedDict
from threading import Lock
class BoundedLRU:
    def __init__(self,capacity):
        if type(capacity) is not int or capacity<1: raise ValueError("Invalid capacity")
        self.capacity=capacity
        self._data=OrderedDict()
        self._lock=Lock()
    def get(self,key,default=None):
        with self._lock:
            if key not in self._data: return default
            self._data.move_to_end(key)
            return self._data[key]
    def put(self,key,value):
        with self._lock:
            self._data[key]=value
            self._data.move_to_end(key)
            return self._data.popitem(last=False) if len(self._data)>self.capacity else None
    def delete(self,key):
        with self._lock:
            if key not in self._data: return False
            del self._data[key]
            return True
    def __len__(self):
        with self._lock: return len(self._data)

    def peek(self,key,default=None):
        with self._lock:return self._data.get(key,default)

    def snapshot(self):
        with self._lock:return tuple(self._data.items())

    def clear(self):
        with self._lock:
            count=len(self._data)
            self._data.clear()
            return count

    def contains(self,key):
        with self._lock: return key in self._data

    def keys(self):
        with self._lock: return tuple(self._data)

    def least_recent(self):
        with self._lock: return next(iter(self._data.items()),None)

    def most_recent(self):
        with self._lock: return next(iter(reversed(self._data.items())),None)

    def touch(self,key):
        with self._lock:
            if key not in self._data: return False
            self._data.move_to_end(key)
            return True

    def resize(self,capacity):
        if type(capacity) is not int or capacity<1: raise ValueError('Invalid capacity')
        with self._lock:
            self.capacity=capacity;evicted=[]
            while len(self._data)>capacity: evicted.append(self._data.popitem(last=False))
            return tuple(evicted)

    def pop(self,key,default=None):
        with self._lock: return self._data.pop(key,default)

    def put_if_absent(self,key,value):
        with self._lock:
            if key in self._data: return False,None
            self._data[key]=value
            return True,self._data.popitem(last=False) if len(self._data)>self.capacity else None

    def get_many(self,keys,default=None):
        if not isinstance(keys,(list,tuple)) or len(keys)>1000: raise ValueError('Invalid keys')
        with self._lock:
            result={}
            for key in keys:
                result[key]=self._data.get(key,default)
                if key in self._data: self._data.move_to_end(key)
            return result

    def delete_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>1000: raise ValueError('Invalid keys')
        with self._lock:
            selected=tuple(k for k in dict.fromkeys(keys) if k in self._data)
            for key in selected: del self._data[key]
            return len(selected)

    def put_many(self,entries):
        rows=_lru_entries(entries)
        evicted=[]
        with self._lock:
            for key,value in rows:
                self._data[key]=value
                self._data.move_to_end(key)
                if len(self._data)>self.capacity:
                    evicted.append(self._data.popitem(last=False))
        return tuple(evicted)

    def peek_many(self,keys):
        rows=_lru_keys(keys)
        with self._lock:
            return {key:self._data[key] for key in rows if key in self._data}

    def missing_keys(self,keys):
        rows=_lru_keys(keys)
        with self._lock:
            return tuple(key for key in rows if key not in self._data)

    def pop_oldest(self):
        with self._lock:
            return self._data.popitem(last=False) if self._data else None

    def pop_newest(self):
        with self._lock:
            return self._data.popitem(last=True) if self._data else None

    def remaining_capacity(self):
        with self._lock:
            return self.capacity-len(self._data)

    def replace_existing(self,key,value):
        with self._lock:
            if key not in self._data:
                return False
            self._data[key]=value
            self._data.move_to_end(key)
            return True

    def checkpoint(self):
        with self._lock:
            return {"capacity":self.capacity,"entries":tuple(self._data.items())}

    def restore(self,document):
        if not isinstance(document,dict) or set(document)!={"capacity","entries"}:
            raise ValueError("Invalid checkpoint")
        rows=_lru_entries(document["entries"])
        with self._lock:
            if type(document["capacity"]) is not int or document["capacity"]!=self.capacity or len(rows)>self.capacity:
                raise ValueError("Checkpoint capacity mismatch")
            self._data=OrderedDict(rows)
        return self

    def clone(self):
        checkpoint=self.checkpoint()
        return BoundedLRU(checkpoint["capacity"]).restore(checkpoint)

    def compare_and_swap(self, key, expected, replacement):
        """Replace a present value only when its type and value match."""
        with self._lock:
            if key not in self._data:
                return False
            current = self._data[key]
            if type(current) is not type(expected) or current != expected:
                return False
            self._data[key] = replacement
            self._data.move_to_end(key)
            return True

    def compare_and_delete(self, key, expected):
        with self._lock:
            if key not in self._data:
                return False
            current = self._data[key]
            if type(current) is not type(expected) or current != expected:
                return False
            del self._data[key]
            return True

    def increment(self, key, amount=1, *, initial=0):
        """Atomically increment an integer, returning value and any eviction."""
        if type(amount) is not int or type(initial) is not int:
            raise TypeError("Expected integer counter")
        with self._lock:
            value = self._data.get(key, initial)
            if type(value) is not int:
                raise TypeError("Expected integer counter")
            value += amount
            self._data[key] = value
            self._data.move_to_end(key)
            evicted = self._data.popitem(last=False) if len(self._data) > self.capacity else None
            return value, evicted

    def evict_oldest(self, count):
        if type(count) is not int or count < 0:
            raise ValueError("Invalid eviction count")
        with self._lock:
            return tuple(self._data.popitem(last=False) for _ in range(min(count, len(self._data))))

    def touch_many(self, keys):
        rows = _lru_keys(keys)
        with self._lock:
            touched = []
            for key in rows:
                if key in self._data:
                    self._data.move_to_end(key)
                    touched.append(key)
            return tuple(touched)


def _lru_keys(keys):
    from itertools import islice
    if isinstance(keys,(str,bytes)):
        raise ValueError("Expected key inventory")
    rows=tuple(islice(keys,1001))
    if len(rows)>1000:
        raise ValueError("Key budget exceeded")
    return tuple(dict.fromkeys(rows))


def _lru_entries(entries):
    from itertools import islice
    rows=tuple(islice(entries,1001))
    if len(rows)>1000 or any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in rows):
        raise ValueError("Invalid cache entries")
    if len({key for key,_ in rows})!=len(rows):
        raise ValueError("Duplicate key")
    return rows

class ExpiringLRU:
    """In-process cache with monotonic expiration and LRU eviction."""
    def __init__(self,capacity,*,clock=None):
        from time import monotonic
        from threading import RLock
        self._cache=BoundedLRU(capacity);self._clock=clock or monotonic;self._guard=RLock()

    def put(self,key,value,ttl):
        import math
        if type(ttl) not in (int,float) or not math.isfinite(ttl) or ttl<=0:raise ValueError("Invalid TTL")
        with self._guard:
            self.prune()
            return self._cache.put(key,(self._clock()+ttl,value))

    def get(self,key,default=None):
        with self._guard:
            row=self._cache.peek(key)
            if row is None:return default
            if row[0]<=self._clock():
                self._cache.delete(key);return default
            self._cache.touch(key);return row[1]

    def ttl(self,key):
        with self._guard:
            row=self._cache.peek(key)
            if row is None:return None
            remaining=row[0]-self._clock()
            if remaining<=0:self._cache.delete(key);return None
            return remaining

    def prune(self):
        with self._guard:
            now=self._clock()
            keys=tuple(k for k,(until,_) in self._cache.snapshot() if until<=now)
            self._cache.delete_many(keys) if len(keys)<=1000 else [self._cache.delete(k) for k in keys]
            return keys

    def forget(self,key):
        with self._guard:return self._cache.delete(key)

    def add(self,key,value,ttl):
        with self._guard:
            if self.ttl(key) is not None:return False
            self.put(key,value,ttl);return True

    def touch(self,key,ttl):
        from math import isfinite
        if type(ttl) not in (int,float) or not isfinite(ttl) or ttl<=0:raise ValueError("Invalid TTL")
        with self._guard:
            now=self._clock()
            row=self._cache.peek(key)
            if row is None:return False
            if row[0]<=now:
                self._cache.delete(key)
                return False
            self._cache.put(key,(now+ttl,row[1]))
            return True

    def pull(self,key,default=None):
        with self._guard:
            value=self.get(key,default);self.forget(key);return value

    def snapshot(self):
        with self._guard:
            self.prune()
            return {key:value for key,(_,value) in self._cache.snapshot()}

    def remember(self,key,loader,ttl):
        from .orm_tools import sync_call
        with self._guard:
            missing=object();value=self.get(key,missing)
            if value is missing:
                value=sync_call(loader);self.put(key,value,ttl)
            return value

    def expiry_inventory(self):
        with self._guard:
            self.prune();now=self._clock()
            return {k:max(0,until-now) for k,(until,_) in self._cache.snapshot()}

    def remaining_capacity(self):
        with self._guard:
            self.prune();return self._cache.remaining_capacity()

    def peek(self,key,default=None):
        with self._guard:
            if self.ttl(key) is None: return default
            return self._cache.peek(key)[1]

    def get_many(self,keys,default=None):
        rows=_lru_keys(keys)
        with self._guard: return {k:self.get(k,default) for k in rows}

    def put_many(self,entries,*,ttl):
        from math import isfinite
        rows=_lru_entries(entries)
        if type(ttl) not in (int,float) or not isfinite(ttl) or ttl<=0: raise ValueError('Invalid TTL')
        with self._guard:
            self.prune();until=self._clock()+ttl
            return tuple((k,v[1]) for k,v in self._cache.put_many((k,(until,v)) for k,v in rows))

    def forget_many(self,keys):
        rows=_lru_keys(keys)
        with self._guard:
            self.prune();return self._cache.delete_many(rows)

    def expiring_keys(self,within):
        from math import isfinite
        if type(within) not in (int,float) or not isfinite(within) or within<0: raise ValueError('Invalid interval')
        return tuple(k for k,v in self.expiry_inventory().items() if v<=within)

    def resize(self,capacity):
        with self._guard:
            self.prune();return tuple((k,v[1]) for k,v in self._cache.resize(capacity))

    def clear(self):
        with self._guard:
            self.prune();return self._cache.clear()

    def require_live(self,key):
        missing=object();value=self.get(key,missing)
        if value is missing: raise KeyError(key)
        return value


def expiry_batch(cache,entries,ttl):
    import math
    rows=_lru_entries(entries)
    if type(ttl) not in (int,float) or not math.isfinite(ttl) or ttl<=0:raise ValueError("Invalid TTL")
    with cache._guard:
        cache.prune()
        end=cache._clock()+ttl
        return cache._cache.put_many([(k,(end,v)) for k,v in rows])

def expiry_peek(cache,key,default=None):
    with cache._guard:
        if cache.ttl(key) is None:return default
        return cache._cache.peek(key)[1]

def expiry_get_many(cache,keys,default=None):
    keys=_lru_keys(keys)
    with cache._guard:return {k:cache.get(k,default) for k in keys}

def expiry_delete_many(cache,keys):
    keys=_lru_keys(keys)
    with cache._guard:
        cache.prune()
        return cache._cache.delete_many(keys)

def expiry_remaining(cache):
    with cache._guard:
        cache.prune()
        return cache._cache.remaining_capacity()

def expiry_ttl_inventory(cache):
    with cache._guard:
        cache.prune()
        now=cache._clock()
        return {k:max(0,end-now) for k,(end,_) in cache._cache.snapshot()}

def expiry_resize(cache,capacity):
    with cache._guard:
        cache.prune()
        return tuple((k,v) for k,(_,v) in cache._cache.resize(capacity))

def expiry_compare_exchange(cache,key,expected,replacement,ttl):
    with cache._guard:
        missing=object()
        current=cache.get(key,missing)
        if current is missing or current!=expected:return False
        cache.put(key,replacement,ttl)
        return True

def expiry_pop_oldest(cache):
    with cache._guard:
        cache.prune()
        row=cache._cache.pop_oldest()
        return None if row is None else (row[0],row[1][1])

def expiry_clear(cache):
    with cache._guard:
        cache.prune()
        return cache._cache.clear()
