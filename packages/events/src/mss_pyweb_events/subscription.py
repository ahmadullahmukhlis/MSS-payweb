from contextlib import contextmanager
from pyweb.services import Events

@contextmanager
def subscription(events,event,listener):
    """Register a unique wrapper, then remove only that subscription on exit."""
    from inspect import iscoroutinefunction,isawaitable,iscoroutine
    if not isinstance(events,Events) or not callable(listener) or iscoroutinefunction(listener):
        raise TypeError("Synchronous event listener required")
    def wrapper(payload):
        result=listener(payload)
        if isawaitable(result):
            if iscoroutine(result):result.close()
            raise TypeError("Synchronous listener required")
        return result
    events.listen(event,wrapper)
    try:yield wrapper
    finally:events.forget(event,wrapper)
