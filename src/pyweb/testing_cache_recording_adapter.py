from copy import deepcopy

class RecordingCache:
    def __init__(self,cache,*,limit=1000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.cache,self.limit=cache,limit
        self.operations=[]
    def _record(self,operation,key):
        if len(self.operations)>=self.limit:raise RuntimeError("Recording limit exceeded")
        self.operations.append((operation,key))
    def get(self,key,default=None):
        self._record("get",key)
        return self.cache.get(key,default)
    def put(self,key,value,ttl=60):
        self._record("put",key)
        return self.cache.put(key,deepcopy(value),ttl)
    def forget(self,key):
        self._record("forget",key)
        return self.cache.forget(key)
    def assert_operation(self,operation,key,*,count=1):
        if self.operations.count((operation,key))!=count:raise AssertionError("Unexpected cache operation count")
