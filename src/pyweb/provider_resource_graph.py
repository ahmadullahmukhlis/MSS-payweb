from contextlib import AsyncExitStack, asynccontextmanager
from graphlib import TopologicalSorter
from types import MappingProxyType

def resource_spec(factory,*,depends=(),kind=None):
    if not callable(factory) or not isinstance(depends,(tuple,list)) or len(depends)>100 or any(not isinstance(n,str) or not n.isidentifier() for n in depends) or len(set(depends))!=len(depends) or kind is not None and not isinstance(kind,type):raise ValueError('Invalid resource specification')
    return {'factory':factory,'depends':tuple(depends),'kind':kind}

def resource_graph(specs):
    if not isinstance(specs,dict) or not 1<=len(specs)<=100 or any(not isinstance(n,str) or not n.isidentifier() or n.startswith('_') or not isinstance(v,dict) or set(v)!={'factory','depends','kind'} for n,v in specs.items()):raise ValueError('Invalid resource graph')
    rows={n:resource_spec(**v) for n,v in specs.items()}
    if any(not set(v['depends'])<=rows.keys() or n in v['depends'] for n,v in rows.items()):raise ValueError('Missing or circular dependency')
    return rows

def resource_order(specs):
    rows=resource_graph(specs)
    return tuple(TopologicalSorter({n:v['depends'] for n,v in rows.items()}).static_order())

def resource_closure(specs,selected):
    rows=resource_graph(specs);order=resource_order(rows)
    if not isinstance(selected,(tuple,list)) or not set(selected)<=rows.keys():raise ValueError('Invalid selection')
    needed=set(selected)
    for name in reversed(order):
        if name in needed:needed.update(rows[name]['depends'])
    return {name:rows[name] for name in order if name in needed}

def resource_dependency_values(spec,values):
    return MappingProxyType({n:values[n] for n in spec['depends']})

def resource_context(specs):
    rows=resource_graph(specs);order=resource_order(rows)
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            values={}
            for name in order:
                spec=rows[name];value=await stack.enter_async_context(spec['factory'](app,resource_dependency_values(spec,values)))
                if spec['kind'] is not None and not isinstance(value,spec['kind']):raise TypeError('Resource type mismatch')
                values[name]=value
            yield MappingProxyType(values)
    return lifespan

def resource_state_lifespan(specs,*,attribute='pyweb_resource_graph'):
    if not isinstance(attribute,str) or not attribute.isidentifier() or attribute.startswith('_'):raise ValueError('Invalid state attribute')
    manager=resource_context(specs)
    @asynccontextmanager
    async def lifespan(app):
        if hasattr(app.state,attribute):raise RuntimeError('Resource state already present')
        async with manager(app) as values:
            setattr(app.state,attribute,values)
            try:yield
            finally:delattr(app.state,attribute)
    return lifespan

def resource_lookup(app,name,*,attribute='pyweb_resource_graph',kind=None):
    value=getattr(app.state,attribute)[name]
    if kind is not None and not isinstance(value,kind):raise TypeError('Resource type mismatch')
    return value

def resource_dependency(name,*,attribute='pyweb_resource_graph',kind=None):
    from starlette.requests import Request
    def resolve(request:Request):return resource_lookup(request.app,name,attribute=attribute,kind=kind)
    return resolve

def compose_resource_lifespan(specs,existing,*,attribute='pyweb_resource_graph'):
    if not callable(existing):raise TypeError('Existing lifespan required')
    manager=resource_state_lifespan(specs,attribute=attribute)
    @asynccontextmanager
    async def lifespan(app):
        async with existing(app) as state:
            async with manager(app):yield state
    return lifespan
