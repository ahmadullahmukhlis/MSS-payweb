from itertools import islice
from threading import Lock

class FailingStorage:
    def __init__(self,storage,*,operations,fail_after=0,fail_count=None):
        if isinstance(operations,(str,bytes)) or type(fail_after) is not int or not 0<=fail_after<=1000000 or (fail_count is not None and (type(fail_count) is not int or not 1<=fail_count<=1000000)):raise ValueError("Invalid fault policy")
        raw=tuple(islice(operations,33))
        if len(raw)>32 or any(not isinstance(n,str) or n not in {"put","get","delete","put_stream","open_read"} for n in raw):raise ValueError("Unsupported operation")
        self.storage=storage
        self.operations=frozenset(raw)
        self.fail_after,self.fail_count=fail_after,fail_count
        self._calls={name:0 for name in self.operations}
        self._lock=Lock()
    def counts(self):
        with self._lock:return dict(self._calls)
    def reset(self):
        with self._lock:
            for name in self._calls:self._calls[name]=0
    def __getattr__(self,name):
        method=getattr(self.storage,name)
        if name not in self.operations:return method
        def fail(*args,**kwargs):
            with self._lock:
                self._calls[name]+=1
                index=self._calls[name]-self.fail_after
                blocked=index>0 and (self.fail_count is None or index<=self.fail_count)
            if blocked:raise OSError("Injected storage failure: "+name)
            return method(*args,**kwargs)
        return fail
