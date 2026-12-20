from contextlib import contextmanager
from collections.abc import Mapping
from .container import Container
@contextmanager
def override_bindings(container,overrides):
    if not isinstance(container,Container):raise TypeError("Container required")
    if not isinstance(overrides,Mapping) or len(overrides)>100:raise ValueError("Invalid override selection")
    values=dict(overrides)
    with container._lock:
        missing=object()
        scope=container._scope.get()
        previous={key:(container._instances.get(key,missing),container._bindings.get(key,missing),scope.get(key,missing) if scope is not None else missing) for key in values}
        def restore(mapping,key,value):
            if value is missing:mapping.pop(key,None)
            else:mapping[key]=value
        try:
            for key,value in values.items():container.instance(key,value)
            yield container
        finally:
            for key,(instance,binding,scoped) in previous.items():
                restore(container._instances,key,instance)
                restore(container._bindings,key,binding)
                if scope is not None:restore(scope,key,scoped)
