from .container import Container
def assert_scoped_isolation(container,key):
    if not isinstance(container,Container):raise TypeError("Container required")
    with container.scope():
        first=container.resolve(key)
        if first is not container.resolve(key):raise AssertionError("Binding is not stable inside a scope")
    with container.scope():
        second=container.resolve(key)
        if second is first:raise AssertionError("Binding leaked across scopes")
        if second is not container.resolve(key):raise AssertionError("Binding is not stable inside a scope")
    return True
