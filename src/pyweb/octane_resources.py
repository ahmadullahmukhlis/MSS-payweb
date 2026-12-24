"""Request-lifetime resource management for long-running ASGI workers."""
from contextlib import AsyncExitStack
from inspect import isawaitable
from contextvars import ContextVar
import asyncio
from types import MappingProxyType
_current=ContextVar("pyweb_octane_resources",default=None)
class Resources:
    def __init__(self,values):
        self._values=MappingProxyType(dict(values));self.closed=False
    def get(self,name):
        if self.closed:raise RuntimeError("Request resources expired")
        return self._values[name]
def resource(name):
    scope=_current.get()
    if scope is None:raise RuntimeError("No active resource scope")
    return scope.get(name)
class ResourceMiddleware:
    def __init__(self,app,*,factories):
        self.app=app;self.factories=MappingProxyType(dict(factories))
        if len(self.factories)>32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in self.factories.items()):raise ValueError("Invalid resource factories")
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            await self.app(scope,receive,send);return
        # Hide an enclosing scope while initializing or cleaning up this one.
        outer=_current.set(None)
        try:
            async with AsyncExitStack() as stack:
                values={}
                for key,factory in self.factories.items():
                    manager=factory()
                    if isawaitable(manager):manager=await manager
                    if callable(getattr(type(manager),"__aenter__",None)) and callable(getattr(type(manager),"__aexit__",None)):
                        values[key]=await stack.enter_async_context(manager)
                    elif callable(getattr(type(manager),"__enter__",None)) and callable(getattr(type(manager),"__exit__",None)):
                        # Sync managers must be nonblocking; use an async adapter for blocking I/O.
                        values[key]=stack.enter_context(manager)
                    else:raise TypeError("Resource factory must return a context manager")
                resources=Resources(values);token=_current.set(resources)
                try:await self.app(scope,receive,send)
                finally:
                    resources.closed=True;_current.reset(token)
        finally:
            _current.reset(outer)

def current_resources():
    s=_current.get()
    if s is None or s.closed:raise RuntimeError('No active resource scope')
    return s

def resource_names():
    return tuple(current_resources()._values)

def has_resource(name):
    return name in current_resources()._values

def resource_many(names):
    if not isinstance(names,(list,tuple)) or len(names)>32 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError('Invalid resource selection')
    s=current_resources()
    return {name:s.get(name) for name in names}

def resource_or(name,default=None):
    s=current_resources()
    return s.get(name) if name in s._values else default

def resource_count():
    return len(resource_names())

def resource_scope_active():
    s=_current.get()
    return s is not None and not s.closed

def resource_dependency(name):
    if not isinstance(name,str) or not name:raise ValueError('Invalid resource name')
    def dependency():return resource(name)
    return dependency

def resource_typed(name,kind):
    if not isinstance(kind,type):raise TypeError('Expected resource type')
    value=resource(name)
    if not isinstance(value,kind):raise TypeError('Unexpected resource type')
    return value

def resource_require(names):
    return MappingProxyType(resource_many(names))
