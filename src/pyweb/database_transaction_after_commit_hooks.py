from contextlib import contextmanager
class AfterCommit:
    def __init__(self,db,*,max_callbacks=100):
        if type(max_callbacks) is not int or not 1<=max_callbacks<=1000:raise ValueError("Invalid callback budget")
        self.db,self.max_callbacks=db,max_callbacks
    @contextmanager
    def transaction(self):
        callbacks=[]
        active=True
        def defer(callback):
            if not active:raise RuntimeError("Transaction closed")
            if not callable(callback) or len(callbacks)>=self.max_callbacks:raise ValueError("Invalid callback")
            callbacks.append(callback)
        try:
            with self.db.transaction() as session:yield session,defer
        finally:active=False
        failures=[]
        for callback in callbacks:
            try:callback()
            except Exception as error:failures.append(error)
        if failures:raise ExceptionGroup("Transaction committed; callback failure",failures)

class CommitCallbacks:
    def __init__(self,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid callback limit")
        self._maximum=maximum
        self._callbacks={}
        self._state="open"

    def register(self,key,callback):
        self.register_many([(key,callback)])
        return key

    def register_many(self,entries):
        from itertools import islice
        if self._state!="open": raise RuntimeError("Registration closed")
        rows=tuple(islice(entries,self._maximum+1))
        if len(rows)+len(self._callbacks)>self._maximum: raise ValueError("Callback budget exceeded")
        if any(not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[0],str) or not row[0] or len(row[0])>128 or not callable(row[1]) for row in rows): raise ValueError("Invalid callbacks")
        keys=[k for k,_ in rows]
        if len(set(keys))!=len(keys) or any(k in self._callbacks for k in keys): raise ValueError("Duplicate callback")
        self._callbacks.update(rows)
        return tuple(keys)

    def cancel(self,key):
        if self._state!="open": raise RuntimeError("Registration closed")
        return self._callbacks.pop(key,None) is not None

    def pending(self):
        return tuple(self._callbacks)

    def remaining(self):
        return self._maximum-len(self._callbacks) if self._state=="open" else 0

    def defer_call(self,key,callback,*args,**kwargs):
        from functools import partial
        if not callable(callback): raise TypeError("Expected callback")
        return self.register(key,partial(callback,*args,**kwargs))

    def discard(self):
        if self._state!="open": raise RuntimeError("Registration closed")
        self._callbacks.clear()
        self._state="discarded"

    def execute(self):
        from .orm_tools import sync_call
        if self._state!="open": raise RuntimeError("Callbacks already closed")
        self._state="executed"
        rows=tuple(self._callbacks.values());self._callbacks.clear()
        results=[];failures=[]
        for callback in rows:
            try: results.append(sync_call(callback))
            except Exception as exc: failures.append(exc)
        if failures: raise ExceptionGroup("Transaction committed; callback failure",failures)
        return tuple(results)

@contextmanager
def keyed_commit_transaction(db,*,maximum=100):
    callbacks=CommitCallbacks(maximum)
    try:
        with db.transaction() as session: yield session,callbacks
    except BaseException:
        callbacks.discard()
        raise
    else: callbacks.execute()

def run_commit_transaction(db,callback,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected transaction callback")
    with keyed_commit_transaction(db,maximum=maximum) as (session,hooks):
        return sync_call(callback,session,hooks)

class SavepointCommitHooks:
    """Callbacks registered in a rolled-back savepoint are discarded."""
    def __init__(self,session,maximum=100):
        if not session.in_transaction():raise RuntimeError("Transaction required")
        self.session=session;self.callbacks=CommitCallbacks(maximum);self._closed=False

    def defer(self,key,callback):
        if self._closed:raise RuntimeError("Hooks closed")
        return self.callbacks.register(key,callback)

    def defer_call(self,key,callback,*args,**kwargs):
        from functools import partial
        if not callable(callback):raise TypeError("Expected callback")
        return self.defer(key,partial(callback,*args,**kwargs))

    def pending(self):
        return self.callbacks.pending()

    def remaining(self):
        return self.callbacks.remaining()

    @contextmanager
    def savepoint(self):
        if self._closed or not self.session.in_transaction():raise RuntimeError("Transaction required")
        original=dict(self.callbacks._callbacks)
        try:
            with self.session.begin_nested():yield self
        except BaseException:
            self.callbacks._callbacks=original
            raise

    def cancel(self,key):
        return self.callbacks.cancel(key)

    def discard(self):
        self._closed=True
        self.callbacks.discard()

    def execute(self):
        if self.session.in_transaction():raise RuntimeError("Transaction still active")
        self._closed=True
        return self.callbacks.execute()

@contextmanager
def savepoint_hook_transaction(db,*,maximum=100):
    hooks=None
    try:
        with db.transaction() as session:
            hooks=SavepointCommitHooks(session,maximum)
            yield session,hooks
    except BaseException:
        if hooks is not None:hooks.discard()
        raise
    else:hooks.execute()

def run_savepoint_hooks(db,callback,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected callback")
    with savepoint_hook_transaction(db,maximum=maximum) as (session,hooks):
        return sync_call(callback,session,hooks)
