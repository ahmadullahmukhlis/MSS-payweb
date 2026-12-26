from fastapi import Request
from .container import Container

def resolve_service(key,*,optional=False,default=None):
    if type(optional) is not bool:raise ValueError("Invalid optional service policy")
    try:hash(key)
    except TypeError:raise ValueError("Invalid service key") from None
    def dependency(request:Request):
        container=getattr(request.app,"container",None)
        if not isinstance(container,Container):raise RuntimeError("Application container required")
        with container._lock:
            if optional and not container.bound(key):return default
            return container.resolve(key)
    return dependency


def request_container(request):
    container=getattr(request.app,'container',None)
    if not isinstance(container,Container): raise RuntimeError('Application container required')
    return container


def service_keys(keys):
    from itertools import islice
    if isinstance(keys,(str,bytes)): raise ValueError('Expected service keys')
    rows=tuple(islice(keys,101))
    try:
        invalid=not 1<=len(rows)<=100 or len(set(rows))!=len(rows)
    except TypeError as exc:raise ValueError('Invalid service key') from exc
    if invalid:raise ValueError('Invalid service selection')
    return rows


def resolve_services(keys):
    rows=service_keys(keys)
    def dependency(request:Request):
        container=request_container(request)
        return container.resolve_many(rows)
    return dependency


def resolve_service_aliases(aliases):
    if not isinstance(aliases,dict) or not 1<=len(aliases)<=100 or any(not isinstance(k,str) or not k for k in aliases): raise ValueError('Invalid aliases')
    rows=dict(aliases);keys=service_keys(tuple(dict.fromkeys(rows.values())))
    def dependency(request:Request):
        values=resolve_services(keys)(request)
        return {k:values[v] for k,v in rows.items()}
    return dependency


def resolve_typed_service(key,expected_type):
    if not isinstance(expected_type,type): raise TypeError('Expected service type')
    resolve=resolve_service(key)
    def dependency(request:Request):
        value=resolve(request)
        if not isinstance(value,expected_type): raise TypeError('Service type mismatch')
        return value
    return dependency


def resolve_service_factory(key,transform):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError('Expected transform')
    resolve=resolve_service(key)
    def dependency(request:Request): return sync_call(transform,resolve(request))
    return dependency


def resolve_optional_services(defaults):
    if not isinstance(defaults,dict) or not 1<=len(defaults)<=100: raise ValueError('Invalid defaults')
    rows=dict(defaults)
    def dependency(request:Request):
        container=request_container(request)
        with container._lock: return {k:container.resolve(k) if container.bound(k) else v for k,v in rows.items()}
    return dependency


def resolve_scoped_service(key):
    def dependency(request:Request):
        container=request_container(request)
        if container.lifetime(key)!='scoped': raise RuntimeError('Scoped binding required')
        return container.resolve(key)
    return dependency


def service_binding_report(request,keys):
    container=request_container(request);rows=service_keys(keys)
    return {k:{'bound':container.bound(k),'lifetime':container.lifetime(k) if container.bound(k) else None} for k in rows}


def install_application_container(app,container):
    if not isinstance(container,Container): raise TypeError('Container required')
    existing=getattr(app,'container',None)
    if existing is not None and existing is not container: raise RuntimeError('Application container already installed')
    app.container=container
    return app

def service_contracts(contracts):
    if not isinstance(contracts,dict):raise TypeError("Expected contracts")
    service_keys(contracts)
    if any(not isinstance(v,type) for v in contracts.values()):raise TypeError("Expected service types")
    return dict(contracts)

def require_service_contracts(container,contracts):
    rows=service_contracts(contracts)
    if any(not container.bound(k) for k in rows):raise LookupError("Service unavailable")
    return rows

def resolve_service_contracts(contracts):
    rows=service_contracts(contracts)
    def dependency(request:Request):
        container=request_container(request)
        with container._lock:
            require_service_contracts(container,rows)
            values=container.resolve_many(tuple(rows))
        if any(not isinstance(v,rows[k]) for k,v in values.items()):raise TypeError("Service contract mismatch")
        return values
    return dependency

def service_permission(request,key,authorize):
    from .orm_tools import sync_call
    if not callable(authorize) or sync_call(authorize,request,key) is not True:
        from fastapi import HTTPException
        raise HTTPException(403,"Service denied")

def resolve_authorized_service(key,authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    resolve=resolve_service(key)
    def dependency(request:Request):
        service_permission(request,key,authorize)
        return resolve(request)
    return dependency

def resolve_authorized_contracts(contracts,authorize):
    if not callable(authorize):raise TypeError('Expected policy')
    rows=service_contracts(contracts)
    resolve=resolve_service_contracts(rows)
    def dependency(request:Request):
        for key in rows:service_permission(request,key,authorize)
        return resolve(request)
    return dependency

def resolve_checked_lifetime(key,lifetime):
    if lifetime not in ("singleton","scoped","transient","instance"):raise ValueError("Invalid lifetime")
    def dependency(request:Request):
        container=request_container(request)
        with container._lock:
            if container.lifetime(key)!=lifetime:raise RuntimeError("Service lifetime mismatch")
            return container.resolve(key)
    return dependency

def resolve_service_pipeline(key,transforms):
    from .orm_tools import sync_call
    if not isinstance(transforms,(list,tuple)) or not 1<=len(transforms)<=32 or any(not callable(fn) for fn in transforms):raise ValueError("Invalid transforms")
    transforms=tuple(transforms);resolve=resolve_service(key)
    def dependency(request:Request):
        value=resolve(request)
        for fn in transforms:value=sync_call(fn,value)
        return value
    return dependency

def service_contract_report(container,contracts):
    rows=service_contracts(contracts)
    return {"bound":tuple(k for k in rows if container.bound(k)),"missing":tuple(k for k in rows if not container.bound(k))}

def resolve_service_scope(contracts):
    resolve=resolve_service_contracts(contracts)
    async def dependency(request:Request):
        container=request_container(request)
        with container.scope():yield resolve(request)
    return dependency

async def async_service_value(value):
    from inspect import isawaitable
    return await value if isawaitable(value) else value

async def async_service_permission(request,key,authorize):
    from fastapi import HTTPException
    if not callable(authorize) or await async_service_value(authorize(request,key)) is not True:raise HTTPException(403,"Service denied")

def resolve_async_service(key,*,expected_type=None):
    if expected_type is not None and not isinstance(expected_type,type):raise TypeError("Invalid type")
    resolver=resolve_service(key)
    async def dependency(request:Request):
        result=await async_service_value(resolver(request))
        if expected_type is not None and not isinstance(result,expected_type):raise TypeError("Service type mismatch")
        return result
    return dependency

def resolve_async_contracts(contracts):
    rows=service_contracts(contracts)
    async def dependency(request:Request):
        container=request_container(request)
        with container._lock:
            require_service_contracts(container,rows)
            values=container.resolve_many(tuple(rows))
        if any(not isinstance(v,rows[k]) for k,v in values.items()):raise TypeError('Service contract mismatch')
        return values
    return dependency

def resolve_async_authorized(key,authorize,*,expected_type=None):
    resolve=resolve_async_service(key,expected_type=expected_type)
    async def dependency(request:Request):
        await async_service_permission(request,key,authorize)
        return await resolve(request)
    return dependency

def resolve_async_authorized_contracts(contracts,authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    rows=service_contracts(contracts);resolve=resolve_async_contracts(rows)
    async def dependency(request:Request):
        for key in rows:await async_service_permission(request,key,authorize)
        return await resolve(request)
    return dependency

def resolve_async_pipeline(key,transforms):
    if not isinstance(transforms,(tuple,list)) or not 1<=len(transforms)<=32 or any(not callable(v) for v in transforms):raise ValueError("Invalid transforms")
    transforms=tuple(transforms)
    resolve=resolve_async_service(key)
    async def dependency(request:Request):
        value=await resolve(request)
        for transform in transforms:value=await async_service_value(transform(value))
        return value
    return dependency

def resolve_async_timeout(key,seconds):
    import asyncio,math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid timeout")
    resolve=resolve_async_service(key)
    async def dependency(request:Request):
        async with asyncio.timeout(seconds):return await resolve(request)
    return dependency

def resolve_async_scope(contracts):
    resolve=resolve_async_contracts(contracts)
    async def dependency(request:Request):
        with request_container(request).scope():yield await resolve(request)
    return dependency

def resolve_async_factory(key,factory):
    if not callable(factory):raise TypeError("Expected factory")
    resolve=resolve_async_service(key)
    async def dependency(request:Request):return await async_service_value(factory(await resolve(request)))
    return dependency
