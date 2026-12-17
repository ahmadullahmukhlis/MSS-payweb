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
