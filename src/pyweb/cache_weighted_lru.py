"""Thread-safe LRU cache with independently bounded item count and weight."""
from collections import OrderedDict
from threading import RLock
from itertools import islice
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

    def put_many(self, entries):
        rows = tuple(islice(entries, 1001))
        if len(rows) > 1000:
            raise ValueError("Batch exceeds budget")
        prepared = tuple(self._entry(*row) for row in rows)
        if len({row[0] for row in prepared}) != len(prepared):
            raise ValueError("Duplicate keys")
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
