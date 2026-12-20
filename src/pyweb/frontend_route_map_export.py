from fastapi.routing import APIRoute
from itertools import islice

def frontend_routes(app,*,names,maximum=1000,methods=None):
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(names,(str,bytes)):
        raise ValueError("Invalid route inventory policy")
    rows=list(islice(names,maximum+1))
    if len(rows)>maximum or any(not isinstance(n,str) or not n.strip() or not n.isprintable() or len(n)>256 for n in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid route names")
    requested=set(rows)
    if methods is not None:
        if isinstance(methods,(str,bytes)): raise ValueError("Expected method inventory")
        allowed=list(islice(methods,10))
        known={"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","TRACE","CONNECT"}
        if not 1<=len(allowed)<=9 or any(not isinstance(m,str) or m not in known for m in allowed) or len(set(allowed))!=len(allowed):
            raise ValueError("Invalid method inventory")
        allowed=set(allowed)
    else: allowed=None
    result={}
    for route in app.routes:
        if not isinstance(route,APIRoute) or route.name not in requested:continue
        if route.name in result:raise ValueError("Ambiguous route name: "+route.name)
        supported=set(route.methods or ())
        if allowed is not None: supported &= allowed
        result[route.name]={"path":route.path_format,"methods":sorted(supported)}
    if requested-result.keys():raise ValueError("Missing named frontend route")
    return dict(sorted(result.items()))
