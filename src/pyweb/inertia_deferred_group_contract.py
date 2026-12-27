from .inertia import deferred,key
def deferred_group(group,loaders,*,max_props=32):
    if not key(group) or not isinstance(loaders,dict) or type(max_props) is not int or not 1<=max_props<=100 or not 1<=len(loaders)<=max_props:raise ValueError("Invalid deferred group")
    if any(not key(name) or not callable(loader) for name,loader in loaders.items()):raise ValueError("Invalid deferred loader")
    return {name:deferred(loader,group=group) for name,loader in loaders.items()}

def validate_groups(groups,*,max_total=100):
    if type(max_total) is not int or not 1<=max_total<=1000 or not isinstance(groups,dict) or not 1<=len(groups)<=32:raise ValueError("Invalid deferred groups")
    result={};seen=set()
    for group,loaders in groups.items():
        deferred_group(group,loaders,max_props=100)
        if seen.intersection(loaders):raise ValueError("Duplicate deferred prop")
        seen.update(loaders)
        if len(seen)>max_total:raise ValueError("Deferred prop budget exceeded")
        result[group]=dict(loaders)
    return result

def compose_groups(groups,*,max_total=100):
    return {name:prop for group,loaders in validate_groups(groups,max_total=max_total).items() for name,prop in deferred_group(group,loaders,max_props=100).items()}

def group_names(groups):
    return tuple(validate_groups(groups))

def group_inventory(groups):
    return {g:tuple(loaders) for g,loaders in validate_groups(groups).items()}

def prop_groups(groups):
    return {name:g for g,names in group_inventory(groups).items() for name in names}

def select_groups(groups,names):
    groups=validate_groups(groups)
    if not isinstance(names,(tuple,list)) or not names or len(names)>1000 or any(not isinstance(n,str) or not key(n) for n in names) or len(set(names))!=len(names) or not set(names)<=groups.keys():raise ValueError("Invalid group selection")
    return {name:groups[name] for name in names}

def select_props(groups,names):
    groups=validate_groups(groups)
    if not isinstance(names,(tuple,list)) or not names or len(names)>1000 or any(not isinstance(n,str) or not key(n) for n in names) or len(set(names))!=len(names) or not set(names)<=prop_groups(groups).keys():raise ValueError("Invalid prop selection")
    selected={g:{n:loaders[n] for n in names if n in loaders} for g,loaders in groups.items()}
    return {g:loaders for g,loaders in selected.items() if loaders}

def group_changes(previous,current):
    a=prop_groups(previous);b=prop_groups(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"moved":tuple(sorted(n for n in a.keys()&b.keys() if a[n]!=b[n]))}

def group_report(groups):
    inventory=group_inventory(groups)
    return {"groups":inventory,"count":len(inventory),"props":sum(map(len,inventory.values()))}

def require_group_props(groups,required):
    from itertools import islice
    if isinstance(required,(str,bytes)):raise ValueError('Expected required prop inventory')
    required=tuple(islice(required,101))
    if len(required)>100 or any(not isinstance(name,str) or not key(name) for name in required):raise ValueError('Invalid required props')
    missing=set(required)-prop_groups(groups).keys()
    if missing:raise ValueError("Required deferred prop missing")
    return compose_groups(groups)


def add_deferred_prop(groups,group,name,loader):
    if not isinstance(group,str) or not key(group) or not isinstance(name,str) or not key(name) or not callable(loader):raise ValueError('Invalid deferred loader')
    rows=validate_groups(groups)
    if name in prop_groups(rows): raise ValueError('Duplicate deferred prop')
    rows.setdefault(group,{})[name]=loader
    return validate_groups(rows)


def remove_deferred_prop(groups,name):
    rows=validate_groups(groups);source=prop_groups(rows).get(name)
    if source is None: raise KeyError(name)
    del rows[source][name]
    if not rows[source]: del rows[source]
    return validate_groups(rows) if rows else {}


def move_deferred_prop(groups,name,target):
    if not isinstance(target,str) or not key(target):raise ValueError('Invalid group')
    rows=validate_groups(groups);source=prop_groups(rows).get(name)
    if source is None: raise KeyError(name)
    if source==target: return rows
    loader=rows[source].pop(name)
    if not rows[source]: del rows[source]
    rows.setdefault(target,{})[name]=loader
    return validate_groups(rows)


def rename_deferred_group(groups,old,new):
    if not isinstance(new,str) or not key(new):raise ValueError('Invalid group')
    rows=validate_groups(groups)
    if old not in rows: raise KeyError(old)
    if old!=new and new in rows: raise ValueError('Duplicate group')
    return validate_groups({new if k==old else k:v for k,v in rows.items()})


def merge_deferred_groups(*groups,max_total=100):
    if not 1<=len(groups)<=32: raise ValueError('Invalid group count')
    result={};seen=set()
    for item in groups:
        for group,loaders in validate_groups(item,max_total=max_total).items():
            if seen&loaders.keys(): raise ValueError('Duplicate deferred prop')
            seen.update(loaders);result.setdefault(group,{}).update(loaders)
    return validate_groups(result,max_total=max_total)


def map_deferred_loader(groups,name,transform):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError('Expected transform')
    rows=validate_groups(groups);source=prop_groups(rows).get(name)
    if source is None: raise KeyError(name)
    loader=rows[source][name]
    rows[source][name]=lambda:sync_call(transform,sync_call(loader))
    return validate_groups(rows)


def resolve_deferred_group(groups,group):
    from .orm_tools import sync_call
    rows=validate_groups(groups)
    return {name:sync_call(loader) for name,loader in rows[group].items()}


def resolve_deferred_props(groups,names):
    from .orm_tools import sync_call
    rows=select_props(groups,names)
    return {name:sync_call(loader) for loaders in rows.values() for name,loader in loaders.items()}


def deferred_provider(groups):
    rows=validate_groups(groups)
    return lambda request:compose_groups(rows)


def deferred_selection_report(groups,names):
    rows=validate_groups(groups);selection=select_props(rows,names)
    return {'groups':tuple(selection),'props':tuple(n for values in selection.values() for n in values),'excluded':tuple(n for n in prop_groups(rows) if n not in names)}

def deferred_group_count(groups):
    return len(group_names(groups))

def deferred_prop_count(groups):
    return len(prop_groups(groups))

def deferred_group_for(groups,name):
    return prop_groups(groups)[name]

def deferred_missing_props(groups,names):
    if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(n,str) or not key(n) for n in names): raise ValueError('Invalid props')
    actual=prop_groups(groups)
    return tuple(n for n in dict.fromkeys(names) if n not in actual)

def deferred_loader(groups,name):
    prepared=validate_groups(groups)
    return prepared[deferred_group_for(prepared,name)][name]

def deferred_replace_loader(groups,name,loader):
    if not callable(loader): raise ValueError('Expected loader')
    prepared=validate_groups(groups);prepared[deferred_group_for(prepared,name)][name]=loader
    return validate_groups(prepared)

def deferred_group_sizes(groups):
    return {k:len(v) for k,v in group_inventory(groups).items()}

def deferred_require_group_size(groups,maximum):
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid size')
    prepared=validate_groups(groups)
    if any(len(v)>maximum for v in prepared.values()): raise ValueError('Group size exceeded')
    return prepared

def deferred_loader_changes(previous,current):
    a,b=map(validate_groups,(previous,current));old,new=prop_groups(a),prop_groups(b)
    return {**group_changes(a,b),'replaced':tuple(sorted(n for n in old.keys()&new.keys() if a[old[n]][n] is not b[new[n]][n]))}

def deferred_resolve_report(groups,names):
    values=resolve_deferred_props(groups,names)
    return {'values':values,'selection':deferred_selection_report(groups,names)}

def deferred_policy(groups,permissions):
    rows=validate_groups(groups)
    if not isinstance(permissions,dict) or set(permissions)!=set(prop_groups(rows)) or any(not callable(v) for v in permissions.values()):
        raise ValueError("Explicit permission required for every prop")
    return {"groups":rows,"permissions":dict(permissions)}

def deferred_allowed(policy,principal,name):
    from .orm_tools import sync_call
    if principal is None or name not in policy["permissions"]:return False
    return sync_call(policy["permissions"][name],principal) is True

def deferred_authorized_names(policy,principal):
    return tuple(name for name in policy["permissions"] if deferred_allowed(policy,principal,name))

def deferred_authorized_groups(policy,principal):
    names=set(deferred_authorized_names(policy,principal))
    result={group:{name:loader for name,loader in loaders.items() if name in names} for group,loaders in policy["groups"].items()}
    return {group:loaders for group,loaders in result.items() if loaders}

def deferred_authorized_selection(policy,principal,names):
    rows=select_props(policy["groups"],names)
    if any(not deferred_allowed(policy,principal,name) for name in names):raise PermissionError("Deferred prop denied")
    return rows

def deferred_authorized_resolve(policy,principal,names):
    from .orm_tools import sync_call
    rows=deferred_authorized_selection(policy,principal,names)
    return {name:sync_call(loader) for loaders in rows.values() for name,loader in loaders.items()}

def deferred_budgeted_loader(loader,maximum):
    from .orm_tools import sync_call
    import json
    from fastapi.encoders import jsonable_encoder
    if not callable(loader) or type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError("Invalid loader budget")
    def resolve():
        value=jsonable_encoder(sync_call(loader))
        if len(json.dumps(value,allow_nan=False,ensure_ascii=False).encode())>maximum:raise ValueError("Deferred prop exceeds budget")
        return value
    return resolve

def deferred_budgeted_groups(groups,limits):
    rows=validate_groups(groups)
    if not isinstance(limits,dict) or set(limits)!=set(prop_groups(rows)):raise ValueError("Explicit prop limits required")
    return {group:{name:deferred_budgeted_loader(loader,limits[name]) for name,loader in loaders.items()} for group,loaders in rows.items()}

def deferred_authorized_provider(groups,permissions,principal_for,*,limits):
    from .orm_tools import sync_call
    if not callable(principal_for):raise TypeError("Expected principal resolver")
    policy=deferred_policy(deferred_budgeted_groups(groups,limits),permissions)
    def provider(request):
        allowed=deferred_authorized_groups(policy,sync_call(principal_for,request))
        return compose_groups(allowed) if allowed else {}
    return provider

def deferred_authorization_report(policy,principal):
    names=deferred_authorized_names(policy,principal)
    return {"allowed":names,"denied":tuple(name for name in policy["permissions"] if name not in names)}

async def async_deferred_call(callback,*args):
    import inspect
    if not callable(callback):raise TypeError("Expected callback")
    value=callback(*args)
    return await value if inspect.isawaitable(value) else value

async def async_deferred_allowed(policy,principal,name):
    if principal is None or name not in policy["permissions"]:return False
    return await async_deferred_call(policy["permissions"][name],principal) is True

async def async_deferred_selection(policy,principal,names):
    rows=select_props(policy["groups"],names)
    for name in names:
        if not await async_deferred_allowed(policy,principal,name):raise PermissionError("Deferred prop denied")
    return rows

def async_deferred_limits(concurrency,maximum):
    if type(concurrency) is not int or not 1<=concurrency<=32 or type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid limits")
    return concurrency,maximum

def async_deferred_encode(value,maximum):
    import json
    from fastapi.encoders import jsonable_encoder
    result=jsonable_encoder(value)
    if len(json.dumps(result,allow_nan=False,ensure_ascii=False).encode())>maximum:raise ValueError("Deferred prop exceeds budget")
    return result

async def async_deferred_resolve(groups,names,*,concurrency=4,maximum=1048576):
    import asyncio
    async_deferred_limits(concurrency,maximum)
    rows=select_props(groups,names);semaphore=asyncio.Semaphore(concurrency)
    async def load(loader):
        async with semaphore:return async_deferred_encode(await async_deferred_call(loader),maximum)
    tasks={}
    async with asyncio.TaskGroup() as batch:
        for loaders in rows.values():
            for name,loader in loaders.items():tasks[name]=batch.create_task(load(loader))
    return async_deferred_encode({name:tasks[name].result() for name in names},maximum)

async def async_deferred_authorized_resolve(policy,principal,names,**options):
    rows=await async_deferred_selection(policy,principal,names)
    return await async_deferred_resolve(rows,names,**options)

async def async_deferred_group_resolve(groups,group,**options):
    rows=select_groups(groups,[group])
    return await async_deferred_resolve(rows,list(rows[group]),**options)

async def async_deferred_authorization_report(policy,principal):
    allowed=[]
    for name in policy["permissions"]:
        if await async_deferred_allowed(policy,principal,name):allowed.append(name)
    return {"allowed":tuple(allowed),"denied":tuple(k for k in policy["permissions"] if k not in allowed)}

async def async_deferred_resolve_report(groups,names,**options):
    return {"values":await async_deferred_resolve(groups,names,**options),"selection":deferred_selection_report(groups,names)}
