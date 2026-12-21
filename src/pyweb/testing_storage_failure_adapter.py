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

    @staticmethod
    def supported_operations():
        return ("put","get","delete","put_stream","open_read")

    def failing_operations(self):
        return tuple(sorted(self.operations))

    def fails_on(self,name):
        return name in self.operations

    def with_failures(self,operations):
        return FailingStorage(self.storage,operations=self.operations.union(operations))

    def without_failures(self,operations):
        return FailingStorage(self.storage,operations=self.operations.difference(operations))

    def healthy(self):
        return FailingStorage(self.storage,operations=())

    def replace_failures(self,operations):
        replacement=FailingStorage(self.storage,operations=operations)
        self.operations=replacement.operations
        return self

    def temporary_failures(self,operations):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            previous=self.operations.copy()
            self.replace_failures(operations)
            try:yield self
            finally:self.operations=previous
        return scope()

    def assert_failure(self,operation,*args,**kwargs):
        if not self.fails_on(operation):raise AssertionError("Failure not configured")
        try:getattr(self,operation)(*args,**kwargs)
        except OSError:return True
        raise AssertionError("Storage failure was not raised")

    def assert_available(self,operation):
        if self.fails_on(operation) or not callable(getattr(self.storage,operation,None)):raise AssertionError("Storage operation unavailable")
        return True


def failure_remaining(adapter,name):
    if not isinstance(adapter,FailingStorage) or name not in adapter.operations: raise ValueError('Unknown failure operation')
    if adapter.fail_count is None: return None
    return max(0,adapter.fail_count-max(0,adapter.counts()[name]-adapter.fail_after))


def failure_calls_before_fault(adapter,name):
    if not isinstance(adapter,FailingStorage) or name not in adapter.operations: raise ValueError('Unknown failure operation')
    return max(0,adapter.fail_after-adapter.counts()[name])


def failure_snapshot(adapter):
    if not isinstance(adapter,FailingStorage): raise TypeError('Expected fault adapter')
    return {'operations':tuple(sorted(adapter.operations)),'calls':adapter.counts(),'fail_after':adapter.fail_after,'fail_count':adapter.fail_count}


def failure_policy(adapter,*,fail_after=0,fail_count=None):
    if not isinstance(adapter,FailingStorage): raise TypeError('Expected fault adapter')
    return FailingStorage(adapter.storage,operations=adapter.operations,fail_after=fail_after,fail_count=fail_count)


def failure_subset(adapter,operations):
    if not isinstance(adapter,FailingStorage): raise TypeError('Expected fault adapter')
    rows=tuple(islice(operations,33))
    if len(rows)>32 or not set(rows)<=adapter.operations: raise ValueError('Unknown fault operation')
    return FailingStorage(adapter.storage,operations=rows,fail_after=adapter.fail_after,fail_count=adapter.fail_count)


def assert_failure_calls(adapter,operation,count):
    if type(count) is not int or count<0 or operation not in adapter.operations: raise ValueError('Invalid call assertion')
    if adapter.counts()[operation]!=count: raise AssertionError('Unexpected operation count')
    return True


def assert_fault_exhausted(adapter,operation):
    if failure_remaining(adapter,operation)!=0: raise AssertionError('Fault sequence not exhausted')
    return True


def retry_storage(adapter,operation,*args,attempts=3,**kwargs):
    if not isinstance(adapter,FailingStorage) or operation not in adapter.supported_operations() or type(attempts) is not int or not 1<=attempts<=100: raise ValueError('Invalid retry operation')
    if operation not in ('get','open_read'): raise ValueError('Only read operations can be safely retried')
    for index in range(attempts):
        try: return getattr(adapter,operation)(*args,**kwargs)
        except OSError:
            if index+1==attempts: raise


def failure_plan(adapter,operation):
    return {'before_failure':failure_calls_before_fault(adapter,operation),'remaining_failures':failure_remaining(adapter,operation),'calls':adapter.counts()[operation]}


def failure_scope(storage,*,operations,fail_after=0,fail_count=None):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        adapter=FailingStorage(storage,operations=operations,fail_after=fail_after,fail_count=fail_count)
        try: yield adapter
        finally: adapter.reset()
    return scope()
