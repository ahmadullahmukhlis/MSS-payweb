from concurrent.futures import Future
from threading import Lock,get_ident

class SingleFlight:
    """Coalesce concurrent loads for the same key in one process."""
    def __init__(self):
        self._lock=Lock()
        self._pending={}
    def load(self,key,loader):
        if not callable(loader): raise TypeError("Expected loader")
        with self._lock:
            entry=self._pending.get(key)
            leader=entry is None
            if entry is not None:
                future,owner=entry
                if owner==get_ident():raise RuntimeError('Recursive single-flight load')
            if leader:
                future=Future()
                self._pending[key]=(future,get_ident())
        if not leader: return future.result()
        try:
            from .orm_tools import sync_call
            value=sync_call(loader)
            future.set_result(value)
            return value
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock: self._pending.pop(key,None)
