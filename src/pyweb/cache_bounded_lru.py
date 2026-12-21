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
