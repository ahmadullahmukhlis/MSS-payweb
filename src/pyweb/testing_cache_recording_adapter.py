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

    def trace(self):
        return tuple(self.operations)

    def matching(self,operation=None,key=None):
        return tuple((op,k) for op,k in self.operations if (operation is None or op==operation) and (key is None or k==key))

    def counts(self):
        from collections import Counter
        return dict(Counter(op for op,key in self.operations))

    def keys(self,operation=None):
        return tuple(dict.fromkeys(key for op,key in self.matching(operation)))

    def assert_sequence(self,*expected):
        if self.trace()!=expected:raise AssertionError("Unexpected cache sequence")

    def assert_no_operation(self,operation,key):
        self.assert_operation(operation,key,count=0)

    def assert_only(self,*operations):
        if any(op not in operations for op,k in self.operations):raise AssertionError("Unexpected cache operation")

    def checkpoint(self):
        return len(self.operations)

    def since(self,checkpoint):
        if type(checkpoint) is not int or not 0<=checkpoint<=len(self.operations):raise ValueError("Invalid checkpoint")
        return tuple(self.operations[checkpoint:])

    def drain(self):
        result=self.trace()
        self.operations.clear()
        return result
