"""Explicit dependency injection with synchronous factories and request scopes."""
from contextlib import contextmanager
from contextvars import ContextVar
from inspect import Parameter, signature
from threading import RLock
from typing import get_type_hints


class _ScopeCache(dict):
    """Shared lifetime marker for copies of the same context."""
    closed = False


class Container:
    def __init__(self):
        self._bindings = {}
        self._tags = {}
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
        if type(singleton) is not bool or type(scoped) is not bool:
            raise ValueError("Expected boolean lifetime flags")
        if singleton and scoped:
            raise ValueError('A binding cannot be both singleton and scoped')
        if not callable(factory):
            raise TypeError('Factory must be callable')
        with self._lock:
            if self.bound(key):return False
            self.bind(key,factory,singleton=singleton,scoped=scoped)
            return True

    def instance(self, key, value):
        with self._lock:
            if any(k==key for k,_ in self._resolving.get()):
                raise RuntimeError("Cannot replace an actively resolving dependency")
            self._bindings.pop(key, None)
            scope = self._active_scope()
            if scope is not None:
                scope.pop(key, None)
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
            scope=self._active_scope()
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
            scope=self._active_scope()
            if scope is None or key not in scope:return False
            del scope[key]
            return True

    def clear_scope(self):
        """Evict all cached dependencies from the current scope only."""
        with self._lock:
            scope=self._active_scope()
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
            for tag in tuple(self._tags):
                self._tags[tag].pop(key, None)
                if not self._tags[tag]:
                    del self._tags[tag]
            scope=self._active_scope()
            if scope is not None:scope.pop(key,None)
            return existed

    def _active_scope(self):
        scope = self._scope.get()
        return None if scope is None or scope.closed else scope

    @contextmanager
    def scope(self):
        cache = _ScopeCache()
        token = self._scope.set(cache)
        try:
            yield self
        finally:
            # A copied context retains the same cache object. Invalidate it
            # before restoring the caller context, and release cached objects.
            with self._lock:
                cache.closed = True
                cache.clear()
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
            scope = self._active_scope()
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
                from inspect import isawaitable,iscoroutine,isgenerator,isasyncgen
                if isawaitable(value):
                    if iscoroutine(value):value.close()
                    raise TypeError("Dependency factories must be synchronous")
                if isgenerator(value):
                    value.close()
                    raise TypeError("Dependency factories must return completed values")
                if isasyncgen(value):
                    raise TypeError("Dependency factories must return completed values")
                if lifetime == 'singleton':
                    self._instances[key] = value
                elif lifetime == 'scoped':
                    scope[key] = (binding, value)
                return value
            finally:
                self._resolving.reset(token)

    def in_scope(self):
        """Report whether the current context has an active dependency scope."""
        return self._active_scope() is not None

    def singleton(self,key,factory):
        self.bind(key,factory,singleton=True)

    def scoped(self,key,factory):
        self.bind(key,factory,scoped=True)

    def alias(self,alias,target):
        with self._lock:
            if alias==target or not self.bound(target) or self.bound(alias):raise ValueError("Invalid dependency alias")
            self.bind(alias,lambda container:container.resolve(target))

    def bound_all(self,keys):
        keys=self._selected_keys(keys)
        if not keys:raise ValueError("Invalid dependency selection")
        with self._lock:return all(self.bound(key) for key in keys)

    def resolved_keys(self):
        with self._lock:return tuple(key for key in self.keys() if self.resolved(key))

    def _selected_keys(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100:raise ValueError("Invalid dependency selection")
        keys=tuple(keys)
        try:unique=len(set(keys))
        except TypeError:raise ValueError("Invalid dependency selection") from None
        if unique!=len(keys):raise ValueError("Duplicate dependency selection")
        return keys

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
        keys=tuple(keys)
        with self._lock:
            try:unique=len(set(keys))
            except TypeError:raise ValueError("Invalid dependency selection") from None
            if unique!=len(keys):raise ValueError("Duplicate dependency keys")
            self._preflight_resolution(keys)
            return {key:self.resolve(key) for key in keys}

    def _preflight_resolution(self,keys):
        stack=self._resolving.get()
        scope=self._active_scope()
        for key in keys:
            if not self.bound(key):raise KeyError(key)
            if key in self._instances:continue
            if any(active==key for active,_ in stack):
                raise RuntimeError(f'Circular dependency: {key!r}')
            if self._bindings[key][1]=='scoped':
                if any(kind=='singleton' for _,kind in stack):
                    raise RuntimeError('Singleton cannot capture a scoped dependency')
                if scope is None:raise RuntimeError('Scoped dependency requires an active scope')

    def autowire(self, cls, *, singleton=False, scoped=False):
        """Register a class using explicitly registered constructor annotations."""
        if not isinstance(cls,type):raise TypeError("Expected class")
        params = signature(cls).parameters
        if any(param.kind==Parameter.POSITIONAL_ONLY for param in params.values()):
            raise TypeError("Cannot autowire positional-only parameters")
        hints = get_type_hints(cls.__init__)

        def factory(container):
            kwargs = {}
            pending = []
            for name, param in params.items():
                if param.kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
                    continue
                if param.kind == Parameter.POSITIONAL_ONLY:
                    raise TypeError(f'Cannot autowire positional-only parameter {name}')
                annotation = hints.get(name, param.annotation)
                if annotation in container._bindings or annotation in container._instances:
                    pending.append((name,annotation))
                elif param.default is Parameter.empty:
                    raise KeyError(f'No binding for {cls.__name__}.{name}')
            with container._lock:
                container._preflight_resolution(annotation for _,annotation in pending)
                for name,annotation in pending:kwargs[name]=container.resolve(annotation)
            return cls(**kwargs)

        self.bind(cls, factory, singleton=singleton, scoped=scoped)

    def resolve_or(self,key,default=None):
        with self._lock:
            return self.resolve(key) if self.bound(key) else default

    def require_bound(self,*keys):
        missing=self.missing_keys(list(keys))
        if missing: raise KeyError(missing)
        return self

    def singleton_if(self,key,factory):
        return self.bind_if(key,factory,singleton=True)

    def scoped_if(self,key,factory):
        return self.bind_if(key,factory,scoped=True)

    def transient(self,key,factory):
        self.bind(key,factory)
        return self

    def aliases(self,target,names):
        names=self._selected_keys(names)
        with self._lock:
            if not self.bound(target) or any(name==target or self.bound(name) for name in names): raise ValueError('Invalid alias selection')
            for name in names: self.alias(name,target)
        return self

    def forget_instances(self,keys):
        keys=self._selected_keys(keys)
        with self._lock: return tuple(key for key in keys if self.forget_instance(key))

    def forget_scoped_many(self,keys):
        keys=self._selected_keys(keys)
        with self._lock: return tuple(key for key in keys if self.forget_scoped(key))

    def _callback_arguments(self,callback,*,arguments=None):
        from collections.abc import Mapping
        from inspect import isawaitable, iscoroutine
        if not callable(callback): raise TypeError('Expected callable')
        supplied={} if arguments is None else arguments
        if not isinstance(supplied,Mapping) or any(not isinstance(key,str) for key in supplied): raise TypeError('Expected named arguments')
        supplied=dict(supplied)
        params=signature(callback).parameters
        if set(supplied)-set(params): raise ValueError('Unexpected arguments')
        from inspect import isroutine
        if isinstance(callback,type):
            hint_target=callback.__init__ if callback.__init__ is not object.__init__ else callback.__new__
        else:
            hint_target=callback if isroutine(callback) else callback.__call__
        hints=get_type_hints(hint_target)
        kwargs={}
        pending=[]
        for name,param in params.items():
            if param.kind==Parameter.POSITIONAL_ONLY: raise TypeError('Positional-only injection is unsupported')
            if param.kind in (Parameter.VAR_POSITIONAL,Parameter.VAR_KEYWORD):
                if name in supplied: raise TypeError('Cannot supply variadic parameter')
                continue
            if name in supplied: kwargs[name]=supplied[name]
            elif self.bound(hints.get(name,param.annotation)): pending.append((name,hints.get(name,param.annotation)))
            elif param.default is Parameter.empty: raise KeyError(name)
        with self._lock:
            self._preflight_resolution(key for _,key in pending)
            for name,key in pending:kwargs[name]=self.resolve(key)
        return kwargs

    def call(self,callback,*,arguments=None):
        from inspect import isawaitable, iscoroutine, iscoroutinefunction
        if iscoroutinefunction(callback) or iscoroutinefunction(getattr(callback,'__call__',None)):
            raise TypeError('Expected synchronous callback')
        result=callback(**self._callback_arguments(callback, arguments=arguments))
        if isawaitable(result):
            if iscoroutine(result): result.close()
            raise TypeError('Expected synchronous callback')
        return result

    async def call_async(self, callback, *, arguments=None):
        """Invoke a dependency-injected callback and await asynchronous results."""
        from inspect import isawaitable,iscoroutine,isgenerator,isasyncgen
        result = callback(**self._callback_arguments(callback, arguments=arguments))
        if isawaitable(result):result=await result
        if isawaitable(result):
            if iscoroutine(result):result.close()
            raise TypeError("Expected completed async callback")
        if isgenerator(result):
            result.close()
            raise TypeError("Expected completed async callback")
        if isasyncgen(result):
            await result.aclose()
            raise TypeError("Expected completed async callback")
        return result

    async def call_async_in_scope(self, callback, *, arguments=None):
        """Keep scoped dependencies alive until asynchronous invocation finishes."""
        with self.scope():
            return await self.call_async(callback, arguments=arguments)

    def build(self,cls,*,arguments=None):
        if not isinstance(cls,type): raise TypeError('Expected class')
        from collections.abc import Mapping
        supplied={} if arguments is None else arguments
        if not isinstance(supplied,Mapping) or any(not isinstance(key,str) for key in supplied): raise TypeError('Expected named arguments')
        supplied=dict(supplied)
        params=signature(cls).parameters
        if set(supplied)-set(params): raise ValueError('Unexpected constructor arguments')
        hints=get_type_hints(cls.__init__)
        kwargs={}
        pending=[]
        for name,param in params.items():
            if param.kind==Parameter.POSITIONAL_ONLY: raise TypeError('Positional-only injection is unsupported')
            if param.kind in (Parameter.VAR_POSITIONAL,Parameter.VAR_KEYWORD):
                if name in supplied: raise TypeError('Cannot supply variadic parameter')
                continue
            if name in supplied: kwargs[name]=supplied[name]
            elif self.bound(hints.get(name,param.annotation)): pending.append((name,hints.get(name,param.annotation)))
            elif param.default is Parameter.empty: raise KeyError(name)
        with self._lock:
            self._preflight_resolution(key for _,key in pending)
            for name,key in pending:kwargs[name]=self.resolve(key)
        return cls(**kwargs)

    def binding_count(self):
        with self._lock: return len(self.keys())

    def resolved_count(self):
        with self._lock: return len(self.resolved_keys())

    def lifetime_counts(self):
        with self._lock: return {k:len(self.keys_by_lifetime(k)) for k in ('instance','singleton','scoped','transient')}

    def scope_keys(self):
        with self._lock:
            scope=self._active_scope()
            if scope is None: raise RuntimeError('No active dependency scope')
            return tuple(key for key,(binding,_) in scope.items() if self._bindings.get(key) is binding)

    def scope_count(self):
        return len(self.scope_keys())

    def resolution_stack(self):
        return tuple(key for key,_ in self._resolving.get())

    def is_resolving(self,key):
        return key in self.resolution_stack()

    def unbound_keys(self,keys):
        return self.missing_keys(keys)

    def reusable_keys(self):
        with self._lock: return tuple(k for k in self.keys() if self.lifetime(k) in ('instance','singleton','scoped'))

    def resolution_status(self,keys):
        checked=self._selected_keys(keys)
        with self._lock: return {k:{'bound':self.bound(k),'lifetime':self.lifetime(k) if self.bound(k) else None,'resolved':self.resolved(k)} for k in checked}


    def instance_many(self, values):
        from collections.abc import Mapping
        if not isinstance(values, Mapping) or len(values) > 100:
            raise ValueError("Invalid instance batch")
        with self._lock:
            stack = {key for key, _ in self._resolving.get()}
            if stack.intersection(values):
                raise RuntimeError("Cannot replace actively resolving dependencies")
            for key, value in values.items():
                self.instance(key, value)
        return self

    def bind_many(self, factories, *, singleton=False, scoped=False):
        from collections.abc import Mapping
        if type(singleton) is not bool or type(scoped) is not bool or (singleton and scoped) or not isinstance(factories, Mapping) or len(factories) > 100 or any(not callable(fn) for fn in factories.values()):
            raise ValueError("Invalid factory batch")
        with self._lock:
            stack = {key for key, _ in self._resolving.get()}
            if stack.intersection(factories):
                raise RuntimeError("Cannot replace actively resolving dependencies")
            for key, factory in factories.items():
                self.bind(key, factory, singleton=singleton, scoped=scoped)
        return self

    def unbind_many(self, keys):
        keys = self._selected_keys(keys)
        with self._lock:
            if set(keys).intersection(k for k, _ in self._resolving.get()):
                raise RuntimeError("Cannot remove actively resolving dependencies")
            return tuple(key for key in keys if self.unbind(key))

    def resolve_optional_many(self, keys, *, default=None):
        keys = self._selected_keys(keys)
        with self._lock:
            return {key: self.resolve(key) if self.bound(key) else default for key in keys}

    def resolve_first_bound(self, keys):
        keys = self._selected_keys(keys)
        with self._lock:
            for key in keys:
                if self.bound(key):
                    return self.resolve(key)
        raise LookupError("No matching dependency")

    def resolve_in_scope(self, key):
        with self.scope():
            return self.resolve(key)

    def call_in_scope(self, callback, *, arguments=None):
        from inspect import isgenerator,isasyncgen
        with self.scope():
            result=self.call(callback, arguments=arguments)
            if isgenerator(result):
                result.close()
                raise TypeError("Expected completed scoped callback")
            if isasyncgen(result):
                raise TypeError("Expected completed scoped callback")
            return result

    def warm_singletons(self, keys):
        keys = self._selected_keys(keys)
        with self._lock:
            if any(self.lifetime(key) != "singleton" for key in keys):
                raise ValueError("Expected singleton bindings")
            return self.resolve_many(keys)

    def evict_singletons(self, keys):
        keys = self._selected_keys(keys)
        with self._lock:
            if any(self.lifetime(key) != "singleton" for key in keys):
                raise ValueError("Expected singleton bindings")
            return tuple(key for key in keys if self.forget_instance(key))

    def require_lifetime(self, key, lifetime):
        if lifetime not in ("singleton", "scoped", "transient", "instance"):
            raise ValueError("Invalid lifetime")
        if self.lifetime(key) != lifetime:
            raise ValueError("Unexpected dependency lifetime")
        return self


    @staticmethod
    def _validate_tag(tag):
        if not isinstance(tag, str) or not tag.strip() or len(tag) > 128:
            raise ValueError("Invalid dependency tag")

    def tag(self, keys, *tags):
        """Associate registered bindings with ordered, deduplicated tags."""
        keys = self._selected_keys(keys)
        if not keys or not tags or len(tags) > 100:
            raise ValueError("Invalid tag selection")
        for tag in tags:
            self._validate_tag(tag)
        with self._lock:
            self.require_bound(*keys)
            for tag in tags:
                members = self._tags.setdefault(tag, {})
                members.update(dict.fromkeys(keys))
        return self

    def tagged_keys(self, tag):
        self._validate_tag(tag)
        with self._lock:
            return tuple(self._tags.get(tag, ()))

    def tagged(self, tag):
        """Resolve tagged services using their original lifetimes."""
        with self._lock:
            return tuple(self.resolve(key) for key in self.tagged_keys(tag))

    def untag(self, keys, tag):
        keys = self._selected_keys(keys)
        self._validate_tag(tag)
        with self._lock:
            members = self._tags.get(tag, {})
            removed = tuple(key for key in keys if key in members)
            for key in removed:
                del members[key]
            if not members:
                self._tags.pop(tag, None)
            return removed

    def tags_for(self, key):
        with self._lock:
            return tuple(tag for tag, members in self._tags.items() if key in members)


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
