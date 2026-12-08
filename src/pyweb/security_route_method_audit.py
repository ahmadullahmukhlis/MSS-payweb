from fastapi.routing import APIRoute

def unexpected_methods(app,*,approved):
    allowed={path:frozenset(methods) for path,methods in approved.items()}
    return sorted((route.path,method) for route in app.routes if isinstance(route,APIRoute) for method in route.methods or () if method not in ("GET","HEAD","OPTIONS") and method not in allowed.get(route.path,()))
