"""Request-lifetime resource management for long-running ASGI workers."""
from contextlib import AsyncExitStack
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
        self.app=app;self.factories=dict(factories)
        if len(self.factories)>32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in self.factories.items()):raise ValueError("Invalid resource factories")
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            await self.app(scope,receive,send);return
        async with AsyncExitStack() as stack:
            values={}
            for key,factory in self.factories.items():values[key]=await stack.enter_async_context(factory())
            resources=Resources(values);token=_current.set(resources)
            try:await self.app(scope,receive,send)
            finally:
                # Context copies retain the same closed marker; never permit detached
                # tasks to reuse resources after the request scope ends.
                resources.closed=True;_current.reset(token)

def current_resources():
    s=_current.get()
    if s is None or s.closed:raise RuntimeError('No active resource scope')
    return s

def resource_names():
    return tuple(current_resources()._values)

def has_resource(name):
    return name in current_resources()._values

def resource_many(names):
    if not isinstance(names,(list,tuple)) or len(names)>32 or len(set(names))!=len(names):raise ValueError('Invalid resource selection')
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
