"""Explicit service facades with request-context-local overrides."""
from contextvars import ContextVar
from contextlib import contextmanager
from collections.abc import Mapping

_UNSET=object()

class ServiceFacade:
    def __init__(self,container,key,*,methods):
        from .container import Container
        if not isinstance(container,Container): raise TypeError('Expected container')
        if not isinstance(methods,(list,tuple)) or not 1<=len(methods)<=100 or any(not isinstance(m,str) or not m.isidentifier() or m.startswith('_') for m in methods) or len(set(methods))!=len(methods):
            raise ValueError('Expected explicit public service methods')
        self.container=container
        self.key=key
        self._methods=tuple(methods)
        self._override=ContextVar('pyweb_facade_override',default=_UNSET)

    def methods(self):
        return self._methods

    def supports(self,name):
        return isinstance(name,str) and name in self._methods

    def bound(self):
        return self.overridden() or self.container.bound(self.key)

    def overridden(self):
        return self._override.get() is not _UNSET

    def resolve(self):
        value=self._override.get()
        return self.container.resolve(self.key) if value is _UNSET else value

    def method(self,name):
        if not self.supports(name): raise AttributeError('Method is not exposed')
        value=getattr(self.resolve(),name)
        if not callable(value): raise TypeError('Expected service method')
        return value

    def call(self,name,*args,**kwargs):
        from .orm_tools import sync_call
        return sync_call(self.method(name),*args,**kwargs)

    async def call_async(self,name,*args,**kwargs):
        from inspect import isawaitable
        result=self.method(name)(*args,**kwargs)
        return await result if isawaitable(result) else result

    @contextmanager
    def using(self,service):
        if any(not callable(getattr(service,name,None)) for name in self._methods):
            raise TypeError('Invalid facade override')
        token=self._override.set(service)
        try: yield self
        finally: self._override.reset(token)

    @contextmanager
    def without_override(self):
        token=self._override.set(_UNSET)
        try: yield self
        finally: self._override.reset(token)
