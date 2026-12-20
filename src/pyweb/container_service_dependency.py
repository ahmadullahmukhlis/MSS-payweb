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
