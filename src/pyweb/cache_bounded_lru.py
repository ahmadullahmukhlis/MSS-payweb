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
