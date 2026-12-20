from copy import deepcopy
from itertools import islice

class RecordingCache:
    def __init__(self,cache,*,limit=1000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.cache,self.limit=cache,limit
        self.operations=[]
    def _record(self,operation,key):
        if len(self.operations)>=self.limit:raise RuntimeError("Recording limit exceeded")
        self.operations.append((operation,deepcopy(key)))
    def get(self,key,default=None):
        self._record("get",key)
        return self.cache.get(key,default)
    def put(self,key,value,ttl=60):
        self._record("put",key)
        return self.cache.put(key,deepcopy(value),ttl)
    def forget(self,key):
        self._record("forget",key)
        return self.cache.forget(key)
    def snapshot(self):return tuple(deepcopy(self.operations))
    def reset(self):self.operations.clear()
    def assert_operation(self,operation,key,*,count=1):
        if operation not in ("get","put","forget") or type(count) is not int or count<0:raise ValueError("Invalid assertion")
        if self.operations.count((operation,key))!=count:raise AssertionError("Unexpected cache operation count")
    def assert_sequence(self,expected):
        rows=tuple(islice(expected,self.limit+1))
        if len(rows)>self.limit or any(not isinstance(row,(tuple,list)) or len(row)!=2 or row[0] not in ("get","put","forget") for row in rows):raise ValueError("Invalid expected operations")
        if self.snapshot()!=tuple(tuple(row) for row in rows):raise AssertionError("Unexpected cache operation sequence")
