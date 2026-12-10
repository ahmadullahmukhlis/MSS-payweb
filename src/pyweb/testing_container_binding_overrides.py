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
