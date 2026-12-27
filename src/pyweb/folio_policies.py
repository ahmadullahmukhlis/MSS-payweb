"""Startup-validated route-specific dependencies for file-based pages."""
from collections.abc import Mapping
from fastapi import Depends
from .page_routes import discover_pages, page_router

def policy_page_router(root, *, authorize, context=None, policies=None, shared_dependencies=()):
    if not isinstance(shared_dependencies, (tuple, list)) or len(shared_dependencies) > 16 or not all(callable(cb) for cb in shared_dependencies):
        raise ValueError('Invalid shared page dependencies')
    if len({id(cb) for cb in shared_dependencies})!=len(shared_dependencies):raise ValueError('Duplicate shared dependency')
    shared = [Depends(cb) for cb in shared_dependencies]
    policies = {} if policies is None else policies
    if not isinstance(policies, Mapping):
        raise TypeError("Expected page dependency mapping")
    pages = discover_pages(root)
    names = {page.name for page in pages}
    if set(policies) - names:
        raise ValueError("Unknown page policy")
    checked = {}
    for name, callbacks in policies.items():
        if not isinstance(callbacks, (list, tuple)) or len(callbacks) > 16 or not all(callable(cb) for cb in callbacks):
            raise ValueError("Invalid page dependencies")
        checked[name] = [Depends(cb) for cb in page_policy_callbacks(callbacks)]
    # Preserve the existing route discovery, rendering and page access policy.
    original = page_router(root, authorize=authorize, context=context)
    from fastapi import APIRouter
    router = APIRouter()
    for route in original.routes:
        router.add_api_route(route.path, route.endpoint, methods=list(route.methods), name=route.name,
            response_class=route.response_class, include_in_schema=False,
            dependencies=shared + checked.get(route.name, []))
    return router

from .orm_tools import sync_call

def page_policy_catalog(root):
    return {page.name:page.path for page in discover_pages(root)}

def page_policy_callbacks(callbacks):
    if not isinstance(callbacks,(tuple,list)) or len(callbacks)>16 or any(not callable(cb) for cb in callbacks):
        raise ValueError("Invalid page dependencies")
    if len({id(cb) for cb in callbacks})!=len(callbacks):raise ValueError('Duplicate page dependency')
    return tuple(callbacks)

def page_policy_registry(root,policies):
    names=page_policy_catalog(root)
    if not isinstance(policies,Mapping) or not set(policies)<=names.keys():
        raise ValueError("Unknown page policy")
    return {name:page_policy_callbacks(callbacks) for name,callbacks in policies.items()}

def page_policy_uncovered(root,policies):
    rows=page_policy_registry(root,policies)
    return tuple(name for name in page_policy_catalog(root) if not rows.get(name))

def page_policy_require(root,policies,*,public=()):
    rows=page_policy_registry(root,policies)
    names=page_policy_catalog(root)
    if not isinstance(public,(tuple,list)) or any(not isinstance(name,str) for name in public) or len(set(public))!=len(public) or not set(public)<=names.keys():
        raise ValueError("Invalid public page selection")
    uncovered=set(page_policy_uncovered(root,rows))-set(public)
    if uncovered: raise ValueError("Page policy coverage incomplete")
    return rows

def page_policy_merge(root,*policies):
    if not 1<=len(policies)<=16: raise ValueError("Invalid policy groups")
    result={}
    for policy in policies:
        for name,callbacks in page_policy_registry(root,policy).items():
            result[name]=page_policy_callbacks((*result.get(name,()),*callbacks))
    return result

def page_policy_prefix(root,prefix,callbacks):
    if not isinstance(prefix,str) or not prefix.startswith("/") or len(prefix)>512 or any(ord(c)<32 or ord(c)==127 for c in prefix) or "//" in prefix or any(v in (".","..") for v in prefix.split("/")):
        raise ValueError("Invalid page prefix")
    callbacks=page_policy_callbacks(callbacks);prefix=prefix.rstrip("/")
    return {name:callbacks for name,path in page_policy_catalog(root).items() if path==prefix or path.startswith(prefix+"/")}

def strict_page_authorization(authorize):
    if not callable(authorize): raise TypeError("Page policy required")
    def check(request,page,params):
        try: return sync_call(authorize,request,page,params) is True
        except TypeError: return False
    return check

def protected_page_router(root,*,authorize,policies,public=(),context=None,shared_dependencies=()):
    rows=page_policy_require(root,policies,public=public)
    return policy_page_router(root,authorize=strict_page_authorization(authorize),context=context,policies=rows,shared_dependencies=page_policy_callbacks(shared_dependencies))

def page_policy_report(root,policies,*,public=()):
    rows=page_policy_registry(root,policies)
    names=page_policy_catalog(root)
    if not isinstance(public,(tuple,list)) or len(set(public))!=len(public) or not set(public)<=names.keys():
        raise ValueError("Invalid public page selection")
    missing=tuple(name for name in page_policy_uncovered(root,rows) if name not in public)
    return {"pages":len(names),"protected":tuple(name for name in names if rows.get(name)),"public":tuple(public),"missing":missing,"ready":not missing}
