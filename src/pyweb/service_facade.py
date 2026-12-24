"""Explicit service facades with request-context-local overrides."""
from contextvars import ContextVar
from contextlib import contextmanager
from collections.abc import Mapping

_UNSET=object()


class _Override:
    """Shared lease invalidated in every copied context when using() exits."""
    def __init__(self,service):
        self.service=service

    def close(self):
        self.service=_UNSET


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
        lease=self._override.get()
        return self.container.bound(self.key) if lease is _UNSET else lease.service is not _UNSET

    def overridden(self):
        lease=self._override.get()
        return lease is not _UNSET and lease.service is not _UNSET

    def resolve(self):
        value=self._override.get()
        if value is _UNSET:
            return self.container.resolve(self.key)
        service=value.service
        if service is _UNSET:
            raise RuntimeError("Facade override scope has expired")
        return service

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
        lease=_Override(service)
        token=self._override.set(lease)
        try: yield self
        finally:
            lease.close()
            self._override.reset(token)

    @contextmanager
    def without_override(self):
        token=self._override.set(_UNSET)
        try: yield self
        finally: self._override.reset(token)

    def supports_all(self, names):
        selected = self._selection(names)
        return all(self.supports(name) for name in selected)

    def missing_methods(self, names):
        return tuple(name for name in self._selection(names) if not self.supports(name))

    @staticmethod
    def _selection(names):
        if not isinstance(names, (tuple, list)) or len(names) > 100 or any(not isinstance(name, str) or not name.isidentifier() or name.startswith("_") for name in names):
            raise ValueError("Invalid method selection")
        return tuple(dict.fromkeys(names))

    def restrict(self, names):
        """Create a facade exposing a smaller interface, with independent overrides."""
        names = self._selection(names)
        if not names or not self.supports_all(names):
            raise ValueError("Invalid facade restriction")
        return ServiceFacade(self.container, self.key, methods=names)

    def interface_report(self):
        service = self.resolve()
        missing = tuple(name for name in self._methods if not callable(getattr(service, name, None)))
        return {"methods": self._methods, "missing": missing, "valid": not missing}

    def require_interface(self):
        if not self.interface_report()["valid"]:
            raise TypeError("Service does not implement facade interface")
        return self

    def call_if_supported(self, name, *args, default=None, **kwargs):
        return self.call(name, *args, **kwargs) if self.supports(name) else default

    @staticmethod
    def _calls(calls, maximum):
        from itertools import islice
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid call budget")
        items = tuple(islice(calls, maximum + 1))
        if len(items) > maximum:
            raise ValueError("Call budget exceeded")
        checked = []
        for item in items:
            if not isinstance(item, (tuple, list)) or len(item) != 3:
                raise ValueError("Expected method, args and kwargs")
            name, args, kwargs = item
            if not isinstance(name, str) or not isinstance(args, (tuple, list)) or len(args) > 100 or not isinstance(kwargs, Mapping) or len(kwargs) > 100 or any(not isinstance(key, str) for key in kwargs):
                raise ValueError("Invalid method call")
            checked.append((name, tuple(args), dict(kwargs)))
        return checked

    def call_many(self, calls, *, maximum=100):
        checked = self._calls(calls, maximum)
        if not all(self.supports(name) for name, _, _ in checked):
            raise AttributeError("Method is not exposed")
        methods = [(self.method(name), args, kwargs) for name, args, kwargs in checked]
        from .orm_tools import sync_call
        return tuple(sync_call(method, *args, **kwargs) for method, args, kwargs in methods)

    async def call_many_async(self, calls, *, maximum=100):
        from inspect import isawaitable
        checked = self._calls(calls, maximum)
        if not all(self.supports(name) for name, _, _ in checked):
            raise AttributeError("Method is not exposed")
        methods = [(self.method(name), args, kwargs) for name, args, kwargs in checked]
        results = []
        for method, args, kwargs in methods:
            result = method(*args, **kwargs)
            results.append(await result if isawaitable(result) else result)
        return tuple(results)

    def method_signature(self, name):
        from inspect import signature
        return signature(self.method(name))

    def bind_arguments(self, name, *args, **kwargs):
        """Validate a proposed invocation without calling the service."""
        return self.method_signature(name).bind(*args, **kwargs)
