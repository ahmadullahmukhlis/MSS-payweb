from contextlib import AsyncExitStack,asynccontextmanager
from collections.abc import Mapping
from types import MappingProxyType
from inspect import isawaitable,iscoroutine

async def _enter_resource(stack,factory,app):
    manager=factory(app)
    if isawaitable(manager):
        if iscoroutine(manager):manager.close()
        raise TypeError("Resource factory must return an async context manager")
    if not callable(getattr(type(manager),"__aenter__",None)) or not callable(getattr(type(manager),"__aexit__",None)):
        raise TypeError("Resource factory must return an async context manager")
    return await stack.enter_async_context(manager)

def managed_lifespan(*factories):
    if len(factories)>100 or not all(callable(f) for f in factories):raise TypeError("Resource factory required")
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            for factory in factories:
                await _enter_resource(stack,factory,app)
            yield
    return lifespan

def resource_factories(factories):
    if not isinstance(factories,dict) or not 1<=len(factories)<=100 or any(not isinstance(k,str) or not k.isidentifier() or not callable(v) for k,v in factories.items()): raise ValueError("Invalid resource factories")
    return dict(factories)

def resource_selection(factories,names):
    items=resource_factories(factories)
    if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(n,str) or n not in items for n in names) or len(set(names))!=len(names):raise ValueError("Invalid resource selection")
    return {k:items[k] for k in names}

def resource_merge(*registries):
    if not 1<=len(registries)<=100:raise ValueError("Invalid resource registries")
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
            for name,fn in items.items():values[name]=await _enter_resource(stack,fn,app)
            yield values
    return lifespan

def resource_lifespan_state(factories,*,attribute='pyweb_resources'):
    if not isinstance(attribute,str) or not attribute.isidentifier() or attribute.startswith("_"): raise ValueError("Invalid state attribute")
    manager=named_lifespan(factories)
    @asynccontextmanager
    async def lifespan(app):
        if hasattr(app.state,attribute): raise RuntimeError("Resource state already exists")
        async with manager(app) as resources:
            setattr(app.state,attribute,MappingProxyType(dict(resources)))
            try: yield
            finally: delattr(app.state,attribute)
    return lifespan

def require_resource(resources,name,kind=None):
    value=resources[name]
    if kind is not None and (not isinstance(kind,type) or not isinstance(value,kind)): raise TypeError("Unexpected resource type")
    return value

def require_resources(resources,requirements):
    if not isinstance(resources,Mapping) or not isinstance(requirements,dict) or len(requirements)>100 or any(not isinstance(k,str) or not isinstance(t,type) for k,t in requirements.items()):raise ValueError("Invalid requirements")
    return {k:require_resource(resources,k,t) for k,t in requirements.items()}

def resource_lifespan_checked(factories,requirements):
    items=resource_factories(factories)
    if not isinstance(requirements,dict) or not requirements.keys()<=items.keys() or any(not isinstance(t,type) for t in requirements.values()): raise ValueError("Invalid requirements")
    requirements=dict(requirements)
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            values={}
            for name,factory in items.items():
                value=await _enter_resource(stack,factory,app)
                if name in requirements and not isinstance(value,requirements[name]):raise TypeError("Unexpected resource type")
                values[name]=value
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
    if not isinstance(dependencies,dict) or not dependencies.keys()<=items.keys():raise ValueError("Invalid dependencies")
    graph={}
    for k in items:
        names=dependencies.get(k,())
        if not isinstance(names,(list,tuple,set,frozenset)) or len(names)>100 or any(not isinstance(n,str) or n not in items for n in names) or len(set(names))!=len(names):raise ValueError("Invalid dependencies")
        graph[k]=tuple(n for n in items if n in names)
    order=tuple(TopologicalSorter(graph).static_order())
    return named_lifespan({k:items[k] for k in order})
