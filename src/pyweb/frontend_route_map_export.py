from fastapi.routing import APIRoute
def frontend_routes(app,*,names):
    requested=set(names)
    result={}
    for route in app.routes:
        if not isinstance(route,APIRoute) or route.name not in requested:continue
        if route.name in result:raise ValueError("Ambiguous route name: "+route.name)
        result[route.name]={"path":route.path_format,"methods":sorted(route.methods or ())}
    if requested-result.keys():raise ValueError("Missing named frontend route")
    return dict(sorted(result.items()))
