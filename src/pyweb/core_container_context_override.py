from contextlib import contextmanager
from .container import Container

@contextmanager
def isolated_container(parent,overrides):
    if not isinstance(parent,Container):raise TypeError("Container required")
    child=Container()
    with parent._lock:
        child._bindings=dict(parent._bindings)
        child._instances=dict(parent._instances)
    for key,value in overrides.items():child.instance(key,value)
    with child.scope():yield child
