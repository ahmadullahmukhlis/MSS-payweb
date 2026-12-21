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
