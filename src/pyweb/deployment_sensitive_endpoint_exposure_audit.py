from fastapi.routing import APIRoute
def exposed_management_routes(app,*,paths=("/docs","/redoc","/openapi.json"),allowed=()):
    targets=set(paths)-set(allowed)
    return sorted({route.path for route in app.routes if getattr(route,"path",None) in targets})
def require_hidden_management_routes(app,**options):
    if exposed_management_routes(app,**options):raise RuntimeError("Management endpoints remain registered")
