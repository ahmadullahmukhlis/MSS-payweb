"""Named priority and wildcard subscriptions for async application events."""
import asyncio
import inspect
import re
from copy import deepcopy
from dataclasses import dataclass
from math import isfinite

_NAME=re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")

def _name(value):
    if not isinstance(value,str) or len(value)>128 or not _NAME.fullmatch(value):raise ValueError("Invalid event name")
    return value

def _pattern(value):
    if not isinstance(value,str):raise ValueError("Invalid pattern")
    _name(value[:-2] if value.endswith(".*") else value)
    return value

def _matches(pattern,event):
    return event.startswith(pattern[:-1]) if pattern.endswith(".*") else event==pattern

async def _call(fn,*args):
    value=fn(*args)
    return await value if inspect.isawaitable(value) else value

@dataclass(frozen=True)
class Subscription:
    identity:str
    pattern:str
    callback:object
    priority:int=0
    once:bool=False

class AsyncSubscriptions:
    """Process-local dispatch, on a single event loop. No durable delivery.

    Snapshot callback inventory before policy checks. Once listeners are
    claimed immediately before invocation, including on handler failure.
    Payload copies isolate mutable event data. No callbacks run in background.
    """
    def __init__(self,*,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid subscription capacity")
        self.maximum=maximum;self._rows={}

    def _validate(self,row):
        if not isinstance(row,Subscription):raise TypeError("Expected subscription")
        _name(row.identity);_pattern(row.pattern)
        if not callable(row.callback) or type(row.priority) is not int or not -1000<=row.priority<=1000 or type(row.once) is not bool:
            raise ValueError("Invalid subscription")
        return row

    def register_many(self,rows):
        if not isinstance(rows,(tuple,list)) or not 1<=len(rows)<=1000:raise ValueError("Invalid subscriptions")
        checked=tuple(self._validate(row) for row in rows)
        identities=[r.identity for r in checked]
        if len(set(identities))!=len(identities) or any(k in self._rows for k in identities):
            raise ValueError("Duplicate subscription")
        if len(self._rows)+len(checked)>self.maximum:raise OverflowError("Subscription capacity exhausted")
        self._rows.update((r.identity,r) for r in checked)
        return tuple(identities)

    def register(self,identity,pattern,callback,*,priority=0,once=False):
        self.register_many([Subscription(identity,pattern,callback,priority,once)])
        return self

    def unregister(self,identity):
        _name(identity)
        return self._rows.pop(identity,None) is not None

    def replace(self,identity,pattern,callback,*,priority=0,once=False):
        row=self._validate(Subscription(identity,pattern,callback,priority,once))
        if identity not in self._rows:raise KeyError(identity)
        self._rows[identity]=row
        return self

    def _plan(self,event):
        _name(event)
        return tuple(sorted((row for row in self._rows.values() if _matches(row.pattern,event)),
                            key=lambda row:-row.priority))

    def matching(self,event):return tuple(row.identity for row in self._plan(event))

    def catalog(self):
        return {k:{"pattern":r.pattern,"priority":r.priority,"once":r.once} for k,r in self._rows.items()}

    def clear_pattern(self,pattern):
        _pattern(pattern)
        ids=tuple(k for k,r in self._rows.items() if r.pattern==pattern)
        for key in ids:del self._rows[key]
        return ids

    def _claim(self,row):
        if not row.once:return True
        # Identity of the immutable registration, not its reusable name.
        if self._rows.get(row.identity) is not row:return False
        del self._rows[row.identity]
        return True

    async def dispatch(self,event,payload=None,*,actor,authorize,timeout=30,settled=False,required=False):
        if type(timeout) not in (int,float) or not isfinite(timeout) or not 0<timeout<=300 or type(settled) is not bool or type(required) is not bool:
            raise ValueError("Invalid dispatch policy")
        if actor is None or not callable(authorize):raise PermissionError("Dispatch denied")
        rows=self._plan(event)
        if required and not rows:raise LookupError("No matching subscriptions")
        snapshot=deepcopy(payload)
        timer=asyncio.timeout(timeout)
        async with timer:
            for row in rows:
                if await _call(authorize,actor,event,row.identity,deepcopy(snapshot)) is not True:
                    raise PermissionError("Dispatch denied")
                if timer.expired():raise TimeoutError("Dispatch expired")
            results={}
            for row in rows:
                if timer.expired():raise TimeoutError("Dispatch expired")
                if not self._claim(row):
                    results[row.identity]={"status":"skipped","reason":"once-unavailable"};continue
                try:
                    value=await _call(row.callback,event,deepcopy(snapshot))
                except Exception as exc:
                    if not settled:raise
                    results[row.identity]={"status":"failed","error_type":type(exc).__name__}
                else:results[row.identity]={"status":"ok","value":value}
            if required and not any(v["status"]=="ok" for v in results.values()):
                raise RuntimeError("No subscription completed")
        if timer.expired():raise TimeoutError("Dispatch expired")
        return results
