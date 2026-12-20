from .container import Container
from itertools import islice

def assert_scoped_isolation(container,key,*,nested=False):
    return assert_scoped_dependencies(container,[key],nested=nested)

def assert_scoped_dependencies(container,keys,*,nested=False):
    if not isinstance(container,Container):raise TypeError("Container required")
    if type(nested) is not bool or isinstance(keys,(str,bytes)):raise ValueError("Invalid scope policy")
    raw=tuple(islice(keys,101))
    if not 1<=len(raw)<=100 or len(set(raw))!=len(raw):raise ValueError("Invalid dependency inventory")
    def stable():
        values={key:container.resolve(key) for key in raw}
        if any(value is not container.resolve(key) for key,value in values.items()):raise AssertionError("Binding is not stable inside a scope")
        return values
    def different(first,second):
        if any(first[key] is second[key] for key in raw):raise AssertionError("Binding leaked across scopes")
    with container.scope():
        first=stable()
        if nested:
            with container.scope():different(first,stable())
            if any(first[key] is not container.resolve(key) for key in raw):raise AssertionError("Outer scope not restored")
    with container.scope():different(first,stable())
    return True
