"""Explicit dependency injection with synchronous factories and request scopes."""
from contextlib import contextmanager
from contextvars import ContextVar
from inspect import Parameter, signature
from threading import RLock
from typing import get_type_hints


class Container:
    def __init__(self):
        self._bindings = {}
        self._instances = {}
        self._lock = RLock()
        self._scope = ContextVar('pyweb_scope', default=None)
        self._resolving = ContextVar('pyweb_resolving', default=())

    def bind(self, key, factory, *, singleton=False, scoped=False):
        if type(singleton) is not bool or type(scoped) is not bool:
            raise ValueError("Expected boolean lifetime flags")
        if singleton and scoped:
            raise ValueError('A binding cannot be both singleton and scoped')
        if not callable(factory):
            raise TypeError('Factory must be callable')
        with self._lock:
            if any(k==key for k,_ in self._resolving.get()):
                raise RuntimeError("Cannot rebind an actively resolving dependency")
            self._bindings[key] = (factory, 'singleton' if singleton else 'scoped' if scoped else 'transient')
            self._instances.pop(key, None)

    def bind_if(self,key,factory,*,singleton=False,scoped=False):
        """Register a default factory only when the key is not already bound."""
        with self._lock:
            if self.bound(key):return False
            self.bind(key,factory,singleton=singleton,scoped=scoped)
            return True

    def instance(self, key, value):
        with self._lock:
            if any(k==key for k,_ in self._resolving.get()):
                raise RuntimeError("Cannot replace an actively resolving dependency")
            self._instances[key] = value

    def instance_if(self,key,value):
        """Register a prebuilt default instance only when no binding exists."""
        with self._lock:
            if self.bound(key):return False
            self.instance(key,value)
            return True

    def lifetime(self,key):
        with self._lock:
            if key in self._bindings:return self._bindings[key][1]
            if key in self._instances:return 'instance'
            raise KeyError(key)

    def bound(self,key):
        with self._lock:
            return key in self._bindings or key in self._instances

    def resolved(self,key):
        """Whether a reusable instance has been resolved in this context."""
        with self._lock:
            if key in self._instances:return True
            scope=self._scope.get()
            if scope is None or key not in scope or key not in self._bindings:return False
            return scope[key][0] is self._bindings[key]

    def forget_instance(self,key):
        """Evict a cached instance while retaining its registered factory."""
        with self._lock:
            if key not in self._instances:return False
            del self._instances[key]
            return True

    def forget_scoped(self,key):
        """Evict one cached dependency in the current scope only."""
        with self._lock:
            scope=self._scope.get()
            if scope is None or key not in scope:return False
            del scope[key]
            return True

    def clear_scope(self):
        """Evict all cached dependencies from the current scope only."""
        with self._lock:
            scope=self._scope.get()
            if scope is None:raise RuntimeError("No active dependency scope")
            count=len(scope)
            scope.clear()
            return count

    def unbind(self,key):
        """Remove a factory and instance, invalidating current-scope cached values."""
        with self._lock:
            if any(k==key for k,_ in self._resolving.get()):
                raise RuntimeError("Cannot remove an actively resolving dependency")
            existed=key in self._bindings or key in self._instances
            self._bindings.pop(key,None)
            self._instances.pop(key,None)
            scope=self._scope.get()
            if scope is not None:scope.pop(key,None)
            return existed

    @contextmanager
    def scope(self):
        token = self._scope.set({})
        try:
            yield self
        finally:
            self._scope.reset(token)

    def resolve(self, key):
        with self._lock:
            if key in self._instances:
                return self._instances[key]
            if key not in self._bindings:
                raise KeyError(key)
            binding = self._bindings[key]
            factory, lifetime = binding
            stack = self._resolving.get()
            if any(k == key for k, _ in stack):
                raise RuntimeError(f'Circular dependency: {key!r}')
            scope = self._scope.get()
            if lifetime == 'scoped':
                if any(kind == 'singleton' for _, kind in stack):
                    raise RuntimeError('Singleton cannot capture a scoped dependency')
                if scope is None:
                    raise RuntimeError('Scoped dependency requires an active scope')
                if key in scope:
                    cached_binding, cached_value = scope[key]
                    if cached_binding is binding:
                        return cached_value
            token = self._resolving.set(stack + ((key, lifetime),))
            try:
                value = factory(self)
                from inspect import isawaitable,iscoroutine
                if isawaitable(value):
                    if iscoroutine(value):value.close()
                    raise TypeError("Dependency factories must be synchronous")
                if lifetime == 'singleton':
                    self._instances[key] = value
                elif lifetime == 'scoped':
                    scope[key] = (binding, value)
                return value
            finally:
                self._resolving.reset(token)

    def in_scope(self):
        """Report whether the current context has an active dependency scope."""
        return self._scope.get() is not None

    def singleton(self,key,factory):
        self.bind(key,factory,singleton=True)

    def scoped(self,key,factory):
        self.bind(key,factory,scoped=True)

    def alias(self,alias,target):
        with self._lock:
            if alias==target or not self.bound(target) or self.bound(alias):raise ValueError("Invalid dependency alias")
            self.bind(alias,lambda container:container.resolve(target))

    def bound_all(self,keys):
        if not isinstance(keys,(list,tuple)) or not keys or len(keys)>100:raise ValueError("Invalid dependency selection")
        with self._lock:return all(self.bound(key) for key in keys)

    def resolved_keys(self):
        with self._lock:return tuple(key for key in self.keys() if self.resolved(key))

    def _selected_keys(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100:raise ValueError("Invalid dependency selection")
        if len(set(keys))!=len(keys):raise ValueError("Duplicate dependency selection")
        return tuple(keys)

    def bound_any(self,keys):
        with self._lock:return any(self.bound(key) for key in self._selected_keys(keys))

    def missing_keys(self,keys):
        with self._lock:return tuple(key for key in self._selected_keys(keys) if not self.bound(key))

    def lifetimes(self,keys):
        with self._lock:return {key:self.lifetime(key) for key in self._selected_keys(keys)}

    def unresolved_keys(self):
        with self._lock:return tuple(key for key in self.keys() if not self.resolved(key))

    def keys_by_lifetime(self,lifetime):
        if lifetime not in ("instance","transient","singleton","scoped"):raise ValueError("Invalid lifetime")
        with self._lock:return tuple(key for key in self.keys() if self.lifetime(key)==lifetime)

    def lifetime(self,key):
        """Return registered lifetime without invoking a factory."""
        with self._lock:
            if key in self._bindings:return self._bindings[key][1]
            if key in self._instances:return "instance"
            raise KeyError(key)

    def keys(self):
        """Snapshot explicit instance and factory registrations without resolving them."""
        with self._lock:
            return tuple(dict.fromkeys((*self._bindings,*self._instances)))

    def catalog(self):
        """Snapshot dependency keys and configured lifetimes without resolution."""
        with self._lock:
            return {key:self.lifetime(key) for key in self.keys()}

    def resolve_many(self,keys):
        """Resolve a bounded explicit selection in one container context."""
        if not isinstance(keys,(tuple,list)) or len(keys)>100:
            raise ValueError("Expected up to 100 dependency keys")
        with self._lock:
            if len(set(keys))!=len(keys):raise ValueError("Duplicate dependency keys")
            for key in keys:
                if not self.bound(key):raise KeyError(key)
            return {key:self.resolve(key) for key in keys}

    def autowire(self, cls, *, singleton=False, scoped=False):
        """Register a class using explicitly registered constructor annotations."""
        if not isinstance(cls,type):raise TypeError("Expected class")
        params = signature(cls).parameters
        if any(param.kind==Parameter.POSITIONAL_ONLY for param in params.values()):
            raise TypeError("Cannot autowire positional-only parameters")
        hints = get_type_hints(cls.__init__)

        def factory(container):
            kwargs = {}
            for name, param in params.items():
                if param.kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
                    continue
                if param.kind == Parameter.POSITIONAL_ONLY:
                    raise TypeError(f'Cannot autowire positional-only parameter {name}')
                annotation = hints.get(name, param.annotation)
                if annotation in container._bindings or annotation in container._instances:
                    kwargs[name] = container.resolve(annotation)
                elif param.default is Parameter.empty:
                    raise KeyError(f'No binding for {cls.__name__}.{name}')
            return cls(**kwargs)

        self.bind(cls, factory, singleton=singleton, scoped=scoped)


class ScopeMiddleware:
    def __init__(self, app, *, container):
        self.app = app
        self.container = container

    async def __call__(self, scope, receive, send):
        if scope['type'] in ('http', 'websocket'):
            with self.container.scope():
                await self.app(scope, receive, send)
        else:
            await self.app(scope, receive, send)
