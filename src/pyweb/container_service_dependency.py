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
    if not 1<=len(rows)<=100 or len(set(rows))!=len(rows): raise ValueError('Invalid service selection')
    return rows


def resolve_services(keys):
    rows=service_keys(keys)
    def dependency(request:Request):
        container=request_container(request)
        return {k:container.resolve(k) for k in rows}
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
