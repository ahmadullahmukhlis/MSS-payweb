from concurrent.futures import Future
from threading import Lock

class SingleFlight:
    """Coalesce concurrent loads for the same key in one process."""
    def __init__(self):
        self._lock=Lock()
        self._pending={}
    def load(self,key,loader):
        if not callable(loader): raise TypeError("Expected loader")
        with self._lock:
            future=self._pending.get(key)
            leader=future is None
            if leader:
                future=Future()
                self._pending[key]=future
        if not leader: return future.result()
        try:
            value=loader()
            future.set_result(value)
            return value
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock: self._pending.pop(key,None)
