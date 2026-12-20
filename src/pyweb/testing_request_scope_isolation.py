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

def validate_keys(keys):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100 or len(set(keys))!=len(keys):raise ValueError("Invalid binding selection")
    return tuple(keys)

def scope_snapshot(container,keys):
    keys=validate_keys(keys)
    with container.scope():return {k:container.resolve(k) for k in keys}

def assert_scope_stability(container,keys):
    keys=validate_keys(keys)
    with container.scope():
        first={k:container.resolve(k) for k in keys}
        if any(container.resolve(k) is not v for k,v in first.items()):raise AssertionError("Unstable scoped binding")
    return True

def scope_samples(container,keys,*,count=3):
    keys=validate_keys(keys)
    if type(count) is not int or not 2<=count<=32:raise ValueError("Invalid scope count")
    return tuple(scope_snapshot(container,keys) for _ in range(count))

def leaked_keys(samples):
    if not samples:raise ValueError("No samples")
    keys=tuple(samples[0])
    if any(set(s)!=set(keys) for s in samples):raise ValueError("Inconsistent samples")
    return tuple(k for k in keys if len({id(s[k]) for s in samples})!=len(samples))

def assert_isolated_keys(container,keys,*,count=3):
    if leaked_keys(scope_samples(container,keys,count=count)):raise AssertionError("Scoped binding leaked")
    return True

def scope_report(container,keys,*,count=3):
    samples=scope_samples(container,keys,count=count)
    return {"scopes":len(samples),"keys":tuple(samples[0]),"leaked":leaked_keys(samples)}

def assert_same_across_scopes(container,key):
    a,b=scope_samples(container,[key],count=2)
    if a[key] is not b[key]:raise AssertionError("Expected shared binding")
    return True

def run_scoped(container,callback):
    if not callable(callback):raise TypeError("Callback required")
    with container.scope():return callback(container)

def run_scope_scenarios(container,callbacks):
    if not isinstance(callbacks,(tuple,list)) or not 1<=len(callbacks)<=32 or any(not callable(c) for c in callbacks):raise ValueError("Invalid scenarios")
    return tuple(run_scoped(container,c) for c in callbacks)
