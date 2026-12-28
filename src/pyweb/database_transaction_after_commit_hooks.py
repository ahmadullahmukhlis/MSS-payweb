from contextlib import contextmanager
from inspect import iscoroutinefunction
from collections.abc import Mapping

def _callback(callback):
    return callable(callback) and not iscoroutinefunction(callback)
class AfterCommit:
    def __init__(self,db,*,max_callbacks=100):
        if type(max_callbacks) is not int or not 1<=max_callbacks<=1000:
            raise ValueError("Invalid callback budget")
        self.db,self.max_callbacks=db,max_callbacks

    @contextmanager
    def transaction(self):
        from inspect import iscoroutinefunction
        from .orm_tools import sync_call
        callbacks=[]
        active=True

        def defer(callback):
            if not active:
                raise RuntimeError("Transaction closed")
            if not callable(callback) or iscoroutinefunction(callback) or len(callbacks)>=self.max_callbacks:
                raise ValueError("Invalid callback")
            callbacks.append(callback)

        try:
            with self.db.transaction() as session:
                try:
                    yield session,defer
                finally:
                    # Commit/rollback hooks cannot register work after the user scope exits.
                    active=False
        except BaseException:
            callbacks.clear()
            raise
        failures=[]
        rows=tuple(callbacks)
        callbacks.clear()
        for callback in rows:
            try:
                sync_call(callback)
            except Exception as error:
                failures.append(error)
        if failures:
            raise ExceptionGroup("Transaction committed; callback failure",failures)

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
        if isinstance(entries,(str,bytes,Mapping)):raise ValueError("Invalid callbacks")
        try:rows=tuple(islice(iter(entries),self._maximum+1))
        except TypeError:raise ValueError("Invalid callbacks") from None
        if len(rows)+len(self._callbacks)>self._maximum: raise ValueError("Callback budget exceeded")
        if any(not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[0],str) or not row[0] or len(row[0])>128 or not _callback(row[1]) for row in rows): raise ValueError("Invalid callbacks")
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
        if not _callback(callback):raise TypeError("Expected synchronous callback")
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
    if not _callback(callback):raise TypeError("Expected synchronous transaction callback")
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
        if not _callback(callback):raise TypeError("Expected synchronous callback")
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
            from .orm_tools import savepoint
            with savepoint(self.session):yield self
        except BaseException:
            self.callbacks._callbacks=original
            raise

    def cancel(self,key):
        if self._closed:raise RuntimeError("Hooks closed")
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
    if not _callback(callback):raise TypeError("Expected synchronous callback")
    with savepoint_hook_transaction(db,maximum=maximum) as (session,hooks):
        return sync_call(callback,session,hooks)

def commit_callback_entries(entries,*,maximum=100):
    callbacks=CommitCallbacks(maximum);callbacks.register_many(entries)
    return tuple(callbacks._callbacks.items())

def commit_callback_plan(entries,*,maximum=100):
    return tuple(k for k,_ in commit_callback_entries(entries,maximum=maximum))

def commit_callback_run(entries,*,maximum=100):
    from .orm_tools import sync_call
    rows=commit_callback_entries(entries,maximum=maximum);result={}
    for key,callback in rows:
        try:result[key]={"ok":True,"result":sync_call(callback)}
        except Exception as exc:result[key]={"ok":False,"error":type(exc).__name__}
    return result

def commit_callback_summary(results):
    if not isinstance(results,dict) or len(results)>1000 or any(not isinstance(k,str) or not isinstance(v,dict) or type(v.get("ok")) is not bool for k,v in results.items()):raise ValueError("Invalid results")
    return {"completed":tuple(k for k,v in results.items() if v["ok"]),"failed":tuple(k for k,v in results.items() if not v["ok"])}

def commit_callback_require(results):
    if commit_callback_summary(results)["failed"]:raise RuntimeError("Transaction committed; callback failure")
    return results

def commit_callback_transaction(db,operation,entries,*,maximum=100):
    from .orm_tools import sync_call
    if not _callback(operation):raise TypeError("Expected synchronous transaction operation")
    rows=commit_callback_entries(entries,maximum=maximum)
    with db.transaction() as session:value=sync_call(operation,session)
    return {"committed":True,"result":value,"callbacks":commit_callback_run(rows,maximum=maximum)}

def commit_callback_authorize(entries,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=commit_callback_entries(entries,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k,_ in rows):raise PermissionError("Callback denied")
    return rows

def commit_callback_authorized_transaction(db,operation,entries,*,actor,authorize,maximum=100):
    return commit_callback_transaction(db,operation,commit_callback_authorize(entries,actor=actor,authorize=authorize,maximum=maximum),maximum=maximum)

def commit_callback_retry_plan(entries,results,*,maximum=100):
    rows=dict(commit_callback_entries(entries,maximum=maximum))
    if rows.keys()!=results.keys():raise ValueError("Callback inventory changed")
    return tuple((k,rows[k]) for k in commit_callback_summary(results)["failed"])

def commit_callback_transaction_report(result):
    if result.get("committed") is not True:raise ValueError("Transaction not committed")
    return {"committed":True,**commit_callback_summary(result["callbacks"])}
