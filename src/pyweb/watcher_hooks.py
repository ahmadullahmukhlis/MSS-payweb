"""Bounded metadata-only observation hooks; inert outside a capture scope."""
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from dataclasses import dataclass, field
from threading import Lock
import time

ACTIONS = {
    'query': ('execute',), 'exception': ('raised',), 'log': ('debug','info','warning','error','critical','other'),
    'cache': ('get','put','forget','clear','prune','flush'), 'mail': ('send',),
    'notification': ('send',), 'schedule': ('run',), 'model': ('insert','update','delete'),
    'redis': ('get','put','forget','publish','receive','lock','renew','release','flush'), 'http': ('request',),
}
CURRENT = ContextVar('pyweb_watcher_capture', default=None)


def internal_sqlite_begin(conn, statement, context):
    """Identify only PyWeb's tagged SQLite transaction bootstrap SQL."""
    return (conn.dialect.name == 'sqlite'
            and context.execution_options.get('_pyweb_internal_sqlite_begin') is True
            and statement.strip().upper() in ('BEGIN', 'BEGIN DEFERRED', 'BEGIN IMMEDIATE', 'BEGIN EXCLUSIVE'))


@dataclass
class Buffer:
    owner: object
    correlation: str
    cap: int
    slow_ms: int
    events: list = field(default_factory=list)
    dropped: int = 0
    closed: bool = False
    lock: Lock = field(default_factory=Lock)

    def add(self, kind, action, outcome='ok', duration_ms=0, status=None, count=1):
        if not isinstance(kind,str) or not isinstance(action,str) or not isinstance(outcome,str) or action not in ACTIONS.get(kind, ()) or outcome not in ('ok','error'):
            return
        import math
        if type(duration_ms) not in (int,float) or (type(duration_ms) is float and not math.isfinite(duration_ms)):
            return
        if type(count) is not int:
            return
        duration_ms=min(max(0,duration_ms),2**63-1)
        with self.lock:
            if self.closed:return
            if len(self.events)>=self.cap:
                self.dropped=min(self.dropped+1, 2**31-1);return
            self.events.append(dict(kind=kind,action=action,outcome=outcome,
                duration_ms=min(max(0,int(duration_ms)),2**63-1),
                slow=kind=='query' and duration_ms>=self.slow_ms,
                status=status if type(status) is int and 100<=status<=599 else None,
                count=min(max(1,int(count)),1000000)))


def emit(kind, action, **metadata):
    buffer=CURRENT.get()
    if buffer is not None:buffer.add(kind,action,**metadata)


@contextmanager
def muted():
    token=CURRENT.set(None)
    try:yield
    finally:CURRENT.reset(token)


def observed(kind, action, *, http=False, also_redis=False):
    def decorate(fn):
        from inspect import iscoroutinefunction
        if iscoroutinefunction(fn):
            @wraps(fn)
            async def async_wrapped(*args, **kwargs):
                buffer = CURRENT.get()
                if buffer is None:
                    return await fn(*args, **kwargs)
                start = time.monotonic()
                outcome, status = 'error', None
                try:
                    result = await fn(*args, **kwargs)
                    if http:
                        status = result.status_code
                    outcome = 'ok' if not http or status < 400 else 'error'
                    return result
                finally:
                    duration = (time.monotonic() - start) * 1000
                    buffer.add(kind, action, outcome, duration, status)
                    if also_redis:
                        buffer.add('redis', action, outcome, duration)
            return async_wrapped
        @wraps(fn)
        def wrapped(*args,**kwargs):
            buffer=CURRENT.get()
            if buffer is None:return fn(*args,**kwargs)
            start=time.monotonic();outcome='error';status=None
            try:
                result=fn(*args,**kwargs)
                if http:status=result.status_code
                outcome='ok' if not http or status<400 else 'error'
                return result
            finally:
                duration=(time.monotonic()-start)*1000
                buffer.add(kind,action,outcome,duration,status)
                if also_redis:buffer.add('redis',action,outcome,duration)
        return wrapped
    return decorate


@observed('schedule','run')
def _run(callback):
    from inspect import isawaitable, iscoroutine
    result = callback()
    if isawaitable(result):
        if iscoroutine(result):
            result.close()
        raise TypeError("Expected synchronous scheduled callback")
    return result


def run_scheduled(owner, callback):
    store=getattr(owner,'watchers',None)
    if store is None or CURRENT.get() is not None:return _run(callback)
    with store.capture():return _run(callback)
