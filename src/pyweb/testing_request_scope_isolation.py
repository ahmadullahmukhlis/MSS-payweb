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

def validate_scoped_keys(container,keys):
    if not isinstance(container,Container) or not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=100 or len(set(keys))!=len(keys):raise ValueError("Invalid scope selection")
    if any(container.lifetime(k)!="scoped" for k in keys):raise ValueError("Scoped bindings required")
    return tuple(keys)

def resolve_stable(container,keys):
    keys=validate_scoped_keys(container,keys)
    rows=container.resolve_many(keys)
    if any(container.resolve(k) is not v for k,v in rows.items()):raise AssertionError("Unstable scope")
    return rows

def assert_distinct_scopes(container,keys):
    keys=validate_scoped_keys(container,keys)
    with container.scope():a=resolve_stable(container,keys)
    with container.scope():b=resolve_stable(container,keys)
    if any(a[k] is b[k] for k in keys):raise AssertionError("Scope leaked")
    return True

def assert_nested_scope(container,keys):
    keys=validate_scoped_keys(container,keys)
    with container.scope():
        a=resolve_stable(container,keys)
        with container.scope():b=resolve_stable(container,keys)
        if any(a[k] is b[k] or container.resolve(k) is not a[k] for k in keys):raise AssertionError("Nested scope leaked")
    return True

def assert_scope_restored(container,key):
    validate_scoped_keys(container,[key])
    with container.scope():
        value=container.resolve(key)
        try:
            with container.scope():raise RuntimeError("probe")
        except RuntimeError:pass
        if container.resolve(key) is not value:raise AssertionError("Outer scope not restored")
    return True

def assert_requires_scope(container,key):
    validate_scoped_keys(container,[key])
    if container.in_scope():raise ValueError("Run outside a scope")
    try:container.resolve(key)
    except RuntimeError:return True
    raise AssertionError("Scoped binding resolved outside scope")

def assert_singleton_shared(container,key):
    if container.lifetime(key) not in ("singleton","instance"):raise ValueError("Shared binding required")
    with container.scope():a=container.resolve(key)
    with container.scope():b=container.resolve(key)
    if a is not b:raise AssertionError("Shared binding changed")
    return True

def assert_eviction(container,key):
    validate_scoped_keys(container,[key])
    with container.scope():
        a=container.resolve(key)
        if not container.forget_scoped(key) or container.resolve(key) is a:raise AssertionError("Scoped eviction failed")
    return True

async def assert_async_isolation(container,keys,*,workers=4):
    import asyncio
    keys=validate_scoped_keys(container,keys)
    if type(workers) is not int or not 2<=workers<=32:raise ValueError("Invalid worker count")
    async def worker():
        with container.scope():
            values=resolve_stable(container,keys)
            await asyncio.sleep(0)
            if any(container.resolve(k) is not v for k,v in values.items()):raise AssertionError("Scope changed")
            return values
    rows=await asyncio.gather(*(worker() for _ in range(workers)))
    if any(len({id(r[k]) for r in rows})!=workers for k in keys):raise AssertionError("Concurrent scope leaked")
    return True

def scope_report(container,keys):
    keys=validate_scoped_keys(container,keys)
    return {"keys":keys,"distinct":assert_distinct_scopes(container,keys),"nested":assert_nested_scope(container,keys)}
