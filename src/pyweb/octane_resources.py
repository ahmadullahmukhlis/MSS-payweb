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
