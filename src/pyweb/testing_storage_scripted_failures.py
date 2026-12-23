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

    def fail_at(self,operation,positions):
        if operation not in OPERATIONS or not isinstance(positions,(tuple,list)) or len(positions)>100 or any(type(n) is not int or not 1<=n<=10000 for n in positions) or len(set(positions))!=len(positions): raise ValueError("Invalid failure schedule")
        with self.lock:
            if any(n<=self.counts[operation] for n in positions): raise ValueError("Failure already passed")
            self.schedule[operation]=frozenset(positions)
        return tuple(sorted(positions))

    def fail_next_n(self,operation,count):
        if operation not in OPERATIONS or type(count) is not int or not 1<=count<=100: raise ValueError("Invalid failure count")
        with self.lock:
            first=self.counts[operation]+1; last=first+count-1
            if last>10000: raise ValueError("Failure schedule exhausted")
            positions=frozenset(range(first,last+1)); self.schedule[operation]=positions
            return tuple(sorted(positions))

    def failure_count(self,operation):
        if operation not in OPERATIONS: raise ValueError("Unknown operation")
        with self.lock: return sum(n<=self.counts[operation] for n in self.schedule.get(operation,()))

    def schedule_snapshot(self):
        with self.lock: return {k:tuple(sorted(v)) for k,v in self.schedule.items()}

    def pending_failure_count(self):
        with self.lock: return sum(n>self.counts[k] for k,v in self.schedule.items() for n in v)

    def assert_failures_consumed(self):
        if self.pending_failure_count(): raise AssertionError("Pending scripted failures")
        return True

    def assert_failure_count(self,operation,count):
        if type(count) is not int or count<0: raise ValueError("Invalid expected count")
        if self.failure_count(operation)!=count: raise AssertionError("Unexpected failure count")
        return True

    def fork(self):
        with self.lock: schedule={k:tuple(sorted(v)) for k,v in self.schedule.items()}
        return ScriptedStorage(self.storage,schedule)

    def reset_scenario(self):
        with self.lock:
            self.counts=dict.fromkeys(OPERATIONS,0); self.schedule.clear()
        return self

    def assert_snapshot(self,expected):
        if not isinstance(expected,dict) or not expected.keys()<=OPERATIONS or any(type(v) is not int or v<0 for v in expected.values()): raise ValueError("Invalid expectations")
        actual=self.snapshot()
        if any(actual[k]!=v for k,v in expected.items()): raise AssertionError("Storage calls differ")
        return True
