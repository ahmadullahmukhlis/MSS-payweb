from contextlib import contextmanager
class OnRollback:
    def __init__(self,db,*,max_callbacks=100):
        if type(max_callbacks) is not int or not 1<=max_callbacks<=1000:raise ValueError("Invalid callback limit")
        self.db,self.max_callbacks=db,max_callbacks
    @contextmanager
    def transaction(self):
        callbacks=[]
        active=True
        def defer(callback):
            if not active:raise RuntimeError("Transaction closed")
            if not callable(callback) or len(callbacks)>=self.max_callbacks:raise ValueError("Invalid rollback callback")
            callbacks.append(callback)
        try:
            with self.db.transaction() as session:yield session,defer
        except Exception as original:
            active=False
            failures=[]
            for callback in reversed(callbacks):
                try:
                    from .orm_tools import sync_call
                    sync_call(callback)
                except Exception as error:failures.append(error)
            if failures:raise ExceptionGroup("Transaction and rollback callback failures",[original,*failures]) from original
            raise
        finally:active=False

class CompensationPlan:
    def __init__(self,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid compensation limit")
        self._maximum=maximum
        self._steps={}
        self._closed=False

    def add(self,key,callback):
        self.add_many([(key,callback)])
        return key

    def add_many(self,steps):
        from itertools import islice
        if self._closed: raise RuntimeError("Plan closed")
        rows=tuple(islice(steps,self._maximum+1))
        if len(rows)+len(self._steps)>self._maximum or any(not isinstance(r,(list,tuple)) or len(r)!=2 or not isinstance(r[0],str) or not r[0] or len(r[0])>128 or not callable(r[1]) for r in rows): raise ValueError("Invalid compensation steps")
        keys=[k for k,_ in rows]
        if len(set(keys))!=len(keys) or set(keys)&self._steps.keys(): raise ValueError("Duplicate compensation")
        self._steps.update(rows)
        return tuple(keys)

    def remove(self,key):
        if self._closed: raise RuntimeError("Plan closed")
        return self._steps.pop(key,None) is not None

    def order(self):
        return tuple(reversed(self._steps))

    def remaining(self):
        return 0 if self._closed else self._maximum-len(self._steps)

    def add_call(self,key,callback,*args,**kwargs):
        from functools import partial
        if not callable(callback): raise TypeError("Expected callback")
        return self.add(key,partial(callback,*args,**kwargs))

    def dismiss(self):
        if self._closed: raise RuntimeError("Plan closed")
        self._closed=True;self._steps.clear()

    def compensate(self):
        from .orm_tools import sync_call
        if self._closed: raise RuntimeError("Plan closed")
        self._closed=True
        rows=tuple(reversed(self._steps.items()));self._steps.clear()
        failures=[];completed=[]
        for key,callback in rows:
            try: sync_call(callback)
            except Exception as exc: failures.append(exc)
            else: completed.append(key)
        if failures: raise ExceptionGroup("Rollback compensation failed",failures)
        return tuple(completed)

@contextmanager
def compensation_transaction(db,*,maximum=100):
    plan=CompensationPlan(maximum)
    try:
        with db.transaction() as session: yield session,plan
    except Exception as original:
        try: plan.compensate()
        except Exception as exc: raise ExceptionGroup("Transaction and compensation failed",[original,exc]) from original
        raise
    else: plan.dismiss()

def run_compensated(db,callback,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with compensation_transaction(db,maximum=maximum) as (session,plan):
        return sync_call(callback,session,plan)
