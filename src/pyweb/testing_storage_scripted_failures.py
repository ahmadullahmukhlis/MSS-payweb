"""Script selected storage call failures for retry and recovery regression tests."""
from threading import Lock
OPERATIONS=frozenset(("put","get","delete","put_stream","open_read"))
class ScriptedStorage:
    def __init__(self,storage,fail_on):
        if not isinstance(fail_on,dict) or not fail_on.keys()<=OPERATIONS: raise ValueError("Invalid operations")
        self.storage=storage;self.schedule={};self.counts=dict.fromkeys(OPERATIONS,0);self.lock=Lock()
        for name,positions in fail_on.items():
            if not isinstance(positions,(tuple,list)) or len(positions)>100 or any(type(n) is not int or not 1<=n<=10000 for n in positions) or len(set(positions))!=len(positions): raise ValueError("Invalid failure schedule")
            self.schedule[name]=frozenset(positions)
    def __getattr__(self,name):
        method=getattr(self.storage,name)
        if name not in OPERATIONS or not callable(method): return method
        def call(*args,**kwargs):
            with self.lock:
                self.counts[name]+=1
                failed=self.counts[name] in self.schedule.get(name,())
            if failed: raise OSError("Injected storage failure: "+name)
            return method(*args,**kwargs)
        return call
    def snapshot(self):
        with self.lock: return dict(self.counts)
