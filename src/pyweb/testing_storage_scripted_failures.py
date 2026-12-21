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

    def calls(self,operation):
        if operation not in OPERATIONS: raise ValueError('Unknown operation')
        with self.lock: return self.counts[operation]

    def total_calls(self):
        with self.lock: return sum(self.counts.values())

    def remaining_failures(self,operation):
        if operation not in OPERATIONS: raise ValueError('Unknown operation')
        with self.lock: return tuple(sorted(n for n in self.schedule.get(operation,()) if n>self.counts[operation]))

    def next_call_fails(self,operation):
        if operation not in OPERATIONS: raise ValueError('Unknown operation')
        with self.lock: return self.counts[operation]+1 in self.schedule.get(operation,())

    def fail_next(self,operation):
        if operation not in OPERATIONS: raise ValueError('Unknown operation')
        with self.lock:
            n=self.counts[operation]+1
            if n>10000: raise ValueError('Failure schedule exhausted')
            self.schedule[operation]=self.schedule.get(operation,frozenset())|{n}
        return n

    def clear_failures(self,operation=None):
        if operation is not None and operation not in OPERATIONS: raise ValueError('Unknown operation')
        with self.lock:
            if operation is None: self.schedule.clear()
            else: self.schedule.pop(operation,None)

    def reset(self):
        with self.lock: self.counts=dict.fromkeys(OPERATIONS,0)

    def assert_calls(self,operation,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if self.calls(operation)!=count: raise AssertionError('Unexpected storage call count')

    def assert_no_calls(self):
        if self.total_calls(): raise AssertionError('Unexpected storage calls')

    def report(self):
        with self.lock: return {name:{'calls':self.counts[name],'remaining_failures':tuple(sorted(n for n in self.schedule.get(name,()) if n>self.counts[name]))} for name in sorted(OPERATIONS)}
