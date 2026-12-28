"""Thread-safe LRU cache with independently bounded item count and weight."""
from collections import OrderedDict
from threading import RLock
from itertools import islice
from collections.abc import Mapping
from .orm_tools import sync_call

_MISSING = object()


class WeightedLRU:
    def __init__(self, *, max_weight, max_items=1000, weigh):
        self._validate_limits(max_weight, max_items)
        if not callable(weigh):
            raise TypeError("Weight callback required")
        self._max_weight, self._max_items = max_weight, max_items
        self._weigh = weigh
        self._data = OrderedDict()
        self._weight = 0
        self._lock = RLock()
        self._hits = self._misses = self._evictions = 0

    @staticmethod
    def _validate_limits(max_weight, max_items):
        if type(max_weight) is not int or not 1 <= max_weight <= 2**63-1:
            raise ValueError("Invalid weight budget")
        if type(max_items) is not int or not 1 <= max_items <= 100000:
            raise ValueError("Invalid item budget")

    def _entry(self, key, value):
        hash(key)
        weight = sync_call(self._weigh, key, value)
        if type(weight) is not int or not 1 <= weight <= 2**63-1:
            raise ValueError("Invalid entry weight")
        return key, value, weight

    def _trim(self):
        evicted = []
        while self._weight > self._max_weight or len(self._data) > self._max_items:
            key, (value, weight) = self._data.popitem(last=False)
            self._weight -= weight
            self._evictions += 1
            evicted.append((key, value))
        return tuple(evicted)

    def _put(self, key, value, weight):
        previous = self._data.pop(key, None)
        if previous is not None:
            self._weight -= previous[1]
        self._data[key] = (value, weight)
        self._weight += weight
        return self._trim()

    def put(self, key, value):
        key, value, weight = self._entry(key, value)
        with self._lock:
            if weight > self._max_weight:
                raise ValueError("Entry exceeds weight budget")
            return self._put(key, value, weight)

    def _prepare_batch(self,entries):
        if isinstance(entries,(str,bytes,Mapping)):raise ValueError("Expected cache entry pairs")
        try:rows=tuple(islice(iter(entries),1001))
        except TypeError:raise ValueError("Expected cache entry pairs") from None
        if len(rows)>1000 or any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in rows):
            raise ValueError("Invalid cache entry batch")
        rows=tuple((key,value) for key,value in rows)
        keys=tuple(key for key,_ in rows)
        self._selection(keys)
        return tuple(self._entry(key,value) for key,value in rows)

    def put_many(self, entries):
        prepared=self._prepare_batch(entries)
        with self._lock:
            if any(weight > self._max_weight for _, _, weight in prepared):
                raise ValueError("Entry exceeds weight budget")
            evicted = []
            for row in prepared:
                evicted.extend(self._put(*row))
            return tuple(evicted)

    def get(self, key, default=None):
        with self._lock:
            if key not in self._data:
                self._misses += 1
                return default
            self._hits += 1
            self._data.move_to_end(key)
            return self._data[key][0]

    def peek(self, key, default=None):
        with self._lock:
            entry = self._data.get(key)
            return default if entry is None else entry[0]

    def pop(self, key, default=None):
        with self._lock:
            entry = self._data.pop(key, None)
            if entry is None:
                return default
            self._weight -= entry[1]
            return entry[0]

    def touch(self, key):
        with self._lock:
            if key not in self._data:
                return False
            self._data.move_to_end(key)
            return True

    def resize(self, *, max_weight, max_items):
        self._validate_limits(max_weight, max_items)
        with self._lock:
            self._max_weight, self._max_items = max_weight, max_items
            return self._trim()

    def snapshot(self):
        with self._lock:
            return tuple((key, value) for key, (value, _) in self._data.items())

    def clear(self):
        with self._lock:
            count = len(self._data)
            self._data.clear()
            self._weight = 0
            return count

    def statistics(self):
        with self._lock:
            return {"items": len(self._data), "weight": self._weight,
                    "max_items": self._max_items, "max_weight": self._max_weight,
                    "hits": self._hits, "misses": self._misses, "evictions": self._evictions}

    @staticmethod
    def _selection(keys):
        if isinstance(keys,(str,bytes,Mapping)):raise ValueError("Expected key inventory")
        try:
            rows=tuple(islice(iter(keys),1001))
            unique=set(rows)
        except TypeError:raise ValueError("Invalid cache keys") from None
        if len(rows)>1000:raise ValueError("Key budget exceeded")
        if len(unique)!=len(rows):raise ValueError("Duplicate keys")
        return rows

    def contains(self,key):
        with self._lock:return key in self._data

    def weight_of(self,key):
        with self._lock:
            row=self._data.get(key)
            return None if row is None else row[1]

    def get_many(self,keys):
        rows=self._selection(keys)
        with self._lock:
            result={}
            for key in rows:
                if key in self._data:
                    self._hits+=1
                    result[key]=self._data[key][0]
                    self._data.move_to_end(key)
                else:self._misses+=1
            return result

    def peek_many(self,keys):
        rows=self._selection(keys)
        with self._lock:return {k:self._data[k][0] for k in rows if k in self._data}

    def pop_many(self,keys,*,require_all=False):
        if type(require_all) is not bool:raise ValueError("Invalid presence policy")
        rows=self._selection(keys)
        with self._lock:
            if require_all and any(k not in self._data for k in rows):return None
            return {k:self.pop(k) for k in rows if k in self._data}

    def touch_many(self,keys):
        rows=self._selection(keys)
        with self._lock:return {k:self.touch(k) for k in rows}

    def put_if_absent(self,key,value):
        key,value,weight=self._entry(key,value)
        with self._lock:
            if key in self._data:return False,()
            if weight>self._max_weight:raise ValueError("Entry exceeds weight budget")
            return True,self._put(key,value,weight)

    def put_without_eviction(self,entries):
        """Publish the complete batch only when no existing entry needs eviction."""
        prepared=self._prepare_batch(entries)
        keys={row[0] for row in prepared}
        with self._lock:
            final_items=len(self._data)+len(keys-self._data.keys())
            final_weight=self._weight+sum(w-(self._data[k][1] if k in self._data else 0)
                                          for k,_,w in prepared)
            if final_items>self._max_items or final_weight>self._max_weight:return False
            for key,_,_ in prepared:
                prior=self._data.pop(key,None)
                if prior is not None:self._weight-=prior[1]
            for key,value,weight in prepared:
                self._data[key]=(value,weight)
                self._weight+=weight
            return True

    def evict_to_weight(self,target):
        if type(target) is not int or target<0:raise ValueError("Invalid target")
        with self._lock:
            removed=[]
            while self._weight>target:
                key,(value,weight)=self._data.popitem(last=False)
                self._weight-=weight
                self._evictions+=1
                removed.append((key,value))
            return tuple(removed)

    def reset_statistics(self):
        with self._lock:
            previous=self.statistics()
            self._hits=self._misses=self._evictions=0
            return previous


    def compare_and_replace(self, key, expected, value, *, allow_eviction=False):
        """Replace an existing value by object identity under the cache lock.

        Using identity rather than equality avoids executing arbitrary equality
        callbacks while holding the lock. Returns (changed, evicted).
        """
        if type(allow_eviction) is not bool:
            raise ValueError("Invalid eviction policy")
        key, value, weight = self._entry(key, value)
        with self._lock:
            entry = self._data.get(key)
            if entry is None or entry[0] is not expected:
                return False, ()
            if weight > self._max_weight:
                raise ValueError("Entry exceeds weight budget")
            if not allow_eviction and self._weight - entry[1] + weight > self._max_weight:
                return False, ()
            return True, self._put(key, value, weight)

    def compare_and_remove(self,key,expected):
        """Remove a present entry only when its stored value has the expected identity."""
        with self._lock:
            row=self._data.get(key)
            if row is None or row[0] is not expected:return False
            del self._data[key]
            self._weight-=row[1]
            return True

    def remaining_capacity(self):
        with self._lock:
            return {"items":self._max_items-len(self._data),"weight":self._max_weight-self._weight}

    def weighted_snapshot(self):
        with self._lock:
            return tuple((key,value,weight) for key,(value,weight) in self._data.items())

    def reweigh(self,key,*,allow_eviction=False):
        """Refresh a mutable value's recorded weight, conditionally publishing by entry identity."""
        if type(allow_eviction) is not bool:raise ValueError("Invalid eviction policy")
        with self._lock:
            row=self._data.get(key)
            if row is None:return False,()
        _,value,weight=self._entry(key,row[0])
        with self._lock:
            if self._data.get(key) is not row:return False,()
            if weight>self._max_weight:raise ValueError("Entry exceeds weight budget")
            if not allow_eviction and self._weight-row[1]+weight>self._max_weight:return False,()
            self._data[key]=(value,weight)
            self._weight+=weight-row[1]
            return True,self._trim()
