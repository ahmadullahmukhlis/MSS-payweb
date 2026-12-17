from contextlib import contextmanager
from .container import Container
@contextmanager
def override_bindings(container,overrides):
    if not isinstance(container,Container):raise TypeError("Container required")
    values=dict(overrides)
    # Hold the reentrant lock for the complete synchronous test context.
    with container._lock:
        missing=object()
        previous={key:container._instances.get(key,missing) for key in values}
        try:
            for key,value in values.items():container.instance(key,value)
            yield container
        finally:
            for key,value in previous.items():
                if value is missing:container._instances.pop(key,None)
                else:container._instances[key]=value

def override_binding(container,key,value):
    return override_bindings(container,{key:value})

@contextmanager
def override_existing(container,overrides):
    values=dict(overrides)
    with container._lock:
        if not all(container.bound(k) for k in values):raise KeyError("Unregistered override")
        with override_bindings(container,values):yield container

@contextmanager
def override_new(container,overrides):
    values=dict(overrides)
    with container._lock:
        if any(container.bound(k) for k in values):raise ValueError("Override key already registered")
        with override_bindings(container,values):yield container

@contextmanager
def override_factory(container,key,factory):
    if not callable(factory):raise TypeError("Factory required")
    with container._lock:
        value=factory(container)
        from inspect import isawaitable,iscoroutine
        if isawaitable(value):
            if iscoroutine(value):value.close()
            raise TypeError("Synchronous factory required")
        with override_binding(container,key,value):yield container

def assert_resolves(container,key,expected):
    actual=container.resolve(key)
    if actual!=expected:raise AssertionError("Unexpected resolved value")
    return actual

def assert_same_instance(container,key):
    first=container.resolve(key)
    if first is not container.resolve(key):raise AssertionError("Expected reusable instance")
    return first

def assert_distinct_instances(container,key):
    first=container.resolve(key);second=container.resolve(key)
    if first is second:raise AssertionError("Expected distinct instances")
    return first,second

def assert_missing_binding(container,key):
    if container.bound(key):raise AssertionError("Unexpected binding")
    return True

def assert_lifetime(container,key,lifetime):
    if container.lifetime(key)!=lifetime:raise AssertionError("Unexpected binding lifetime")
    return True

def assert_scope_isolated(container,key):
    with container.scope():first=container.resolve(key)
    with container.scope():second=container.resolve(key)
    if first is second:raise AssertionError("Expected isolated scoped instances")
    return first,second
