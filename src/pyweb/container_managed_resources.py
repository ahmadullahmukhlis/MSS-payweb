from contextlib import ExitStack,contextmanager

@contextmanager
def managed_scope(container,resources):
    """Resolve explicitly registered context-manager factories in order."""
    resources=tuple(resources)
    if len(resources)>100 or len(set(resources))!=len(resources):raise ValueError("Invalid resource list")
    with container.scope(),ExitStack() as stack:
        values={}
        for key in resources:
            manager=container.resolve(key)
            values[key]=stack.enter_context(manager)
        yield values


def resource_inventory(resources):
    from itertools import islice
    if isinstance(resources,(str,bytes)): raise ValueError('Expected resource keys')
    rows=tuple(islice(resources,101))
    if len(rows)>100 or len(set(rows))!=len(rows): raise ValueError('Invalid resources')
    return rows


def require_resources(container,resources):
    rows=resource_inventory(resources)
    if any(not container.bound(k) for k in rows): raise LookupError('Unbound resource')
    return rows


def resource_aliases(container,aliases):
    if not isinstance(aliases,dict) or len(aliases)>100 or any(not isinstance(k,str) or not k for k in aliases): raise ValueError('Invalid aliases')
    @contextmanager
    def scope():
        keys=require_resources(container,tuple(dict.fromkeys(aliases.values())))
        with managed_scope(container,keys) as values: yield {k:values[v] for k,v in aliases.items()}
    return scope()


def resource_call(container,resources,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with managed_scope(container,require_resources(container,resources)) as values: return sync_call(callback,values)


def resource_single(container,key):
    @contextmanager
    def scope():
        with managed_scope(container,require_resources(container,[key])) as values: yield values[key]
    return scope()


def resource_group_keys(groups):
    if not isinstance(groups,dict) or len(groups)>32: raise ValueError('Invalid groups')
    return resource_inventory(tuple(dict.fromkeys(k for v in groups.values() for k in resource_inventory(v))))


def resource_groups(container,groups):
    rows={k:resource_inventory(v) for k,v in groups.items()};keys=resource_group_keys(rows)
    @contextmanager
    def scope():
        with managed_scope(container,require_resources(container,keys)) as values: yield {k:{n:values[n] for n in group} for k,group in rows.items()}
    return scope()


def resource_report(container,resources):
    rows=resource_inventory(resources)
    return {'bound':tuple(k for k in rows if container.bound(k)),'missing':tuple(k for k in rows if not container.bound(k))}


def resource_transform(container,resources,transforms):
    from .orm_tools import sync_call
    rows=resource_inventory(resources)
    if not isinstance(transforms,dict) or not transforms.keys()<=set(rows) or any(not callable(v) for v in transforms.values()): raise ValueError('Invalid transforms')
    @contextmanager
    def scope():
        with managed_scope(container,require_resources(container,rows)) as values: yield {k:sync_call(transforms[k],v) if k in transforms else v for k,v in values.items()}
    return scope()


def resource_pipeline(container,resources,callbacks):
    from .orm_tools import sync_call
    if not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=100 or any(not callable(v) for v in callbacks): raise ValueError('Invalid callbacks')
    with managed_scope(container,require_resources(container,resources)) as values: return tuple(sync_call(v,values) for v in callbacks)
