"""Startup-validated route-specific dependencies for file-based pages."""
from collections.abc import Mapping
from fastapi import Depends
from .page_routes import discover_pages, page_router

def policy_page_router(root, *, authorize, context=None, policies=None, shared_dependencies=()):
    if not isinstance(shared_dependencies, (tuple, list)) or len(shared_dependencies) > 16 or not all(callable(cb) for cb in shared_dependencies):
        raise ValueError('Invalid shared page dependencies')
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
        checked[name] = [Depends(cb) for cb in callbacks]
    # Preserve the existing route discovery, rendering and page access policy.
    original = page_router(root, authorize=authorize, context=context)
    from fastapi import APIRouter
    router = APIRouter()
    for route in original.routes:
        router.add_api_route(route.path, route.endpoint, methods=list(route.methods), name=route.name,
            response_class=route.response_class, include_in_schema=False,
            dependencies=shared + checked.get(route.name, []))
    return router
