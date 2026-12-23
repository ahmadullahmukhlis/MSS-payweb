from contextlib import AsyncExitStack,asynccontextmanager

def managed_lifespan(*factories):
    if not all(callable(f) for f in factories):raise TypeError("Resource factory required")
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            for factory in factories:
                await stack.enter_async_context(factory(app))
            yield
    return lifespan

def resource_factories(factories):
    if not isinstance(factories,dict) or not 1<=len(factories)<=100 or any(not isinstance(k,str) or not k.isidentifier() or not callable(v) for k,v in factories.items()): raise ValueError("Invalid resource factories")
    return dict(factories)

def resource_selection(factories,names):
    items=resource_factories(factories)
    if not isinstance(names,(list,tuple)) or len(set(names))!=len(names) or not set(names)<=items.keys(): raise ValueError("Invalid resource selection")
    return {k:items[k] for k in names}

def resource_merge(*registries):
    result={}
    for registry in registries:
        items=resource_factories(registry)
        if result.keys()&items.keys(): raise ValueError("Duplicate resource")
        result.update(items)
    return resource_factories(result)

def named_lifespan(factories):
    items=resource_factories(factories)
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            values={}
            for name,fn in items.items(): values[name]=await stack.enter_async_context(fn(app))
            yield values
    return lifespan

def resource_lifespan_state(factories,*,attribute='pyweb_resources'):
    if not isinstance(attribute,str) or not attribute.isidentifier() or attribute.startswith("_"): raise ValueError("Invalid state attribute")
    manager=named_lifespan(factories)
    @asynccontextmanager
    async def lifespan(app):
        if hasattr(app.state,attribute): raise RuntimeError("Resource state already exists")
        async with manager(app) as resources:
            setattr(app.state,attribute,resources)
            try: yield
            finally: delattr(app.state,attribute)
    return lifespan

def require_resource(resources,name,kind=None):
    value=resources[name]
    if kind is not None and (not isinstance(kind,type) or not isinstance(value,kind)): raise TypeError("Unexpected resource type")
    return value

def require_resources(resources,requirements):
    if not isinstance(requirements,dict) or len(requirements)>100: raise ValueError("Invalid requirements")
    return {k:require_resource(resources,k,t) for k,t in requirements.items()}

def resource_lifespan_checked(factories,requirements):
    items=resource_factories(factories)
    if not isinstance(requirements,dict) or not requirements.keys()<=items.keys() or any(not isinstance(t,type) for t in requirements.values()): raise ValueError("Invalid requirements")
    manager=named_lifespan(items)
    @asynccontextmanager
    async def lifespan(app):
        async with manager(app) as values:
            require_resources(values,requirements)
            yield values
    return lifespan

def resource_lifespan_optional(factories,enabled):
    items=resource_selection(factories,enabled)
    if items: return named_lifespan(items)
    @asynccontextmanager
    async def empty(app): yield {}
    return empty

def resource_lifespan_dependencies(factories,dependencies):
    from graphlib import TopologicalSorter
    items=resource_factories(factories)
    if not isinstance(dependencies,dict) or not dependencies.keys()<=items.keys() or any(not set(v)<=items.keys() for v in dependencies.values()): raise ValueError("Invalid dependencies")
    order=tuple(TopologicalSorter({k:tuple(dependencies.get(k,())) for k in items}).static_order())
    return named_lifespan({k:items[k] for k in order})
