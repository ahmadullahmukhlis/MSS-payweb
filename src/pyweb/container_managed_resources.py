from contextlib import ExitStack,contextmanager

@contextmanager
def managed_scope(container,resources):
    """Resolve explicitly registered context-manager factories in order."""
    resources=require_resources(container,resources)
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
    try:
        invalid=len(rows)>100 or len(set(rows))!=len(rows)
    except TypeError as exc:
        raise ValueError('Invalid resource key') from exc
    if invalid: raise ValueError('Invalid resources')
    return rows


def require_resources(container,resources):
    rows=resource_inventory(resources)
    if any(not container.bound(k) for k in rows): raise LookupError('Unbound resource')
    return rows


def resource_aliases(container,aliases):
    if not isinstance(aliases,dict) or len(aliases)>100 or any(not isinstance(k,str) or not k for k in aliases): raise ValueError('Invalid aliases')
    aliases=dict(aliases)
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
    if not isinstance(groups,dict) or len(groups)>32:raise ValueError('Invalid groups')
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

from contextlib import AsyncExitStack,asynccontextmanager

@asynccontextmanager
async def async_managed_scope(container,resources):
    rows=require_resources(container,resources)
    with container.scope():
        async with AsyncExitStack() as stack:
            values={}
            for key in rows:
                manager=container.resolve(key)
                if hasattr(manager,"__aenter__"): values[key]=await stack.enter_async_context(manager)
                else: values[key]=stack.enter_context(manager)
            yield values

@asynccontextmanager
async def async_resource_single(container,key):
    async with async_managed_scope(container,[key]) as values: yield values[key]

@asynccontextmanager
async def async_resource_aliases(container,aliases):
    if not isinstance(aliases,dict) or len(aliases)>100 or any(not isinstance(k,str) or not k for k in aliases): raise ValueError("Invalid aliases")
    aliases=dict(aliases)
    async with async_managed_scope(container,tuple(dict.fromkeys(aliases.values()))) as values: yield {k:values[v] for k,v in aliases.items()}

async def async_resource_call(container,resources,callback):
    from inspect import isawaitable
    if not callable(callback): raise TypeError("Expected callback")
    async with async_managed_scope(container,resources) as values:
        result=callback(values)
        return await result if isawaitable(result) else result

async def async_resource_pipeline(container,resources,callbacks):
    from inspect import isawaitable
    if not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=100 or any(not callable(v) for v in callbacks): raise ValueError("Invalid callbacks")
    async with async_managed_scope(container,resources) as values:
        results=[]
        for callback in callbacks:
            result=callback(values);results.append(await result if isawaitable(result) else result)
        return tuple(results)

@asynccontextmanager
async def async_resource_groups(container,groups):
    if not isinstance(groups,dict): raise ValueError("Invalid groups")
    rows={k:resource_inventory(v) for k,v in groups.items()}
    keys=resource_group_keys(rows)
    async with async_managed_scope(container,keys) as values: yield {k:{n:values[n] for n in group} for k,group in rows.items()}

@asynccontextmanager
async def async_resource_transform(container,resources,transforms):
    from inspect import isawaitable
    rows=resource_inventory(resources)
    if not isinstance(transforms,dict) or not transforms.keys()<=set(rows) or any(not callable(v) for v in transforms.values()): raise ValueError("Invalid transforms")
    async with async_managed_scope(container,rows) as values:
        output={}
        for k,v in values.items():
            result=transforms[k](v) if k in transforms else v
            output[k]=await result if isawaitable(result) else result
        yield output

def resource_dependency(container,resources):
    rows=require_resources(container,resources)
    def dependency():
        with managed_scope(container,rows) as values: yield values
    return dependency

def async_resource_dependency(container,resources):
    rows=require_resources(container,resources)
    async def dependency():
        async with async_managed_scope(container,rows) as values: yield values
    return dependency

async def async_resource_with_timeout(container,resources,callback,*,seconds):
    import asyncio,math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0: raise ValueError("Invalid timeout")
    timer=asyncio.timeout(seconds)
    async with timer:
        result=await async_resource_call(container,resources,callback)
    if timer.expired():raise TimeoutError('Resource deadline exceeded')
    return result

def resource_value_contract(container,contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=100 or any(not isinstance(v,type) for v in contracts.values()):raise ValueError("Invalid resource contract")
    require_resources(container,contracts)
    return dict(contracts)

def resource_check_values(values,contracts):
    if values.keys()!=contracts.keys() or any(not isinstance(v,contracts[k]) for k,v in values.items()):raise TypeError("Resource type mismatch")
    return values

@contextmanager
def resource_checked_scope(container,contracts):
    contracts=resource_value_contract(container,contracts)
    with managed_scope(container,contracts) as values:yield resource_check_values(values,contracts)

@asynccontextmanager
async def async_resource_checked_scope(container,contracts):
    contracts=resource_value_contract(container,contracts)
    async with async_managed_scope(container,contracts) as values:yield resource_check_values(values,contracts)

def resource_checked_call(container,contracts,callback):
    from .orm_tools import sync_call
    with resource_checked_scope(container,contracts) as values:return sync_call(callback,values)

async def async_resource_checked_call(container,contracts,callback):
    from inspect import isawaitable
    async with async_resource_checked_scope(container,contracts) as values:
        result=callback(values)
        return await result if isawaitable(result) else result

def resource_authorized_contract(container,contracts,*,actor,authorize):
    from .orm_tools import sync_call
    contracts=resource_value_contract(container,contracts)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in contracts):raise PermissionError("Resource denied")
    return contracts

def resource_checked_dependency(container,contracts):
    contracts=resource_value_contract(container,contracts)
    def dependency():
        with resource_checked_scope(container,contracts) as values:yield values
    return dependency

def async_resource_checked_dependency(container,contracts):
    contracts=resource_value_contract(container,contracts)
    async def dependency():
        async with async_resource_checked_scope(container,contracts) as values:yield values
    return dependency

def resource_health_checks(container,contracts,checks):
    from .orm_tools import sync_call
    contracts=resource_value_contract(container,contracts)
    if not isinstance(checks,dict) or not checks.keys()<=contracts.keys() or any(not callable(v) for v in checks.values()):raise ValueError("Invalid checks")
    with resource_checked_scope(container,contracts) as values:return {k:sync_call(check,values[k]) is True for k,check in checks.items()}

def resource_dependency_graph(graph):
    from .queue_job_dependency_graph import normalized_graph
    if not isinstance(graph,dict) or not 1<=len(graph)<=100:raise ValueError("Invalid resource graph")
    return normalized_graph(graph)

def resource_dependency_order(graph):
    from .queue_job_dependency_graph import dependency_order
    return dependency_order(resource_dependency_graph(graph))

def resource_dependency_selection(graph,targets):
    from .queue_job_dependency_graph import job_subgraph
    return job_subgraph(resource_dependency_graph(graph),targets)

def resource_dependency_require(container,graph):
    return require_resources(container,resource_dependency_order(graph))

@contextmanager
def resource_ordered_scope(container,graph):
    with managed_scope(container,resource_dependency_require(container,graph)) as values:yield values

@asynccontextmanager
async def resource_ordered_async_scope(container,graph):
    async with async_managed_scope(container,resource_dependency_require(container,graph)) as values:yield values

def resource_ordered_call(container,graph,callback):
    from .orm_tools import sync_call
    with resource_ordered_scope(container,graph) as values:return sync_call(callback,values)

async def resource_ordered_async_call(container,graph,callback):
    from inspect import isawaitable
    async with resource_ordered_async_scope(container,graph) as values:
        result=callback(values)
        return await result if isawaitable(result) else result

def resource_ordered_dependency(container,graph):
    graph=resource_dependency_graph(graph)
    def dependency():
        with resource_ordered_scope(container,graph) as values:yield values
    return dependency

def resource_dependency_report(container,graph):
    rows=resource_dependency_graph(graph);order=resource_dependency_order(rows)
    return {"order":order,"missing":tuple(k for k in order if not container.bound(k)),"edges":sum(map(len,rows.values()))}
