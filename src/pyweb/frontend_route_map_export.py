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

def validate_names(names):
    from itertools import islice
    if isinstance(names,str):raise ValueError("Expected route names")
    names=tuple(islice(names,101))
    if not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid route names")
    return names

def checked_routes(app,names):
    return frontend_routes(app,names=validate_names(names))

def route_parameters(path):
    import re
    return tuple(re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\}",path))

def route_metadata(app,names):
    return {n:{**r,"parameters":route_parameters(r["path"])} for n,r in checked_routes(app,names).items()}

def route_url(app,names,name,parameters):
    from urllib.parse import quote
    rows=route_metadata(app,names)
    if name not in rows:raise LookupError("Route unavailable")
    row=rows[name]
    if not isinstance(parameters,dict) or set(parameters)!=set(row["parameters"]):raise ValueError("Invalid parameters")
    path=row["path"]
    for k,v in parameters.items():
        if not isinstance(v,str) or not v or v in (".","..") or "/" in v or "\\" in v or any(ord(c)<32 or ord(c)==127 for c in v):raise ValueError("Invalid path segment")
        path=path.replace("{"+k+"}",quote(v,safe=""))
    return path

def routes_for_method(routes,method):
    return tuple(sorted(n for n,r in routes.items() if method.upper() in r["methods"]))

def route_changes(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}

def route_json(app,names):
    import json
    return json.dumps(route_metadata(app,names),sort_keys=True,separators=(",",":"))

def route_digest(app,names):
    import hashlib
    return hashlib.sha256(route_json(app,names).encode()).hexdigest()

def route_report(app,names):
    rows=route_metadata(app,names)
    return {"routes":rows,"count":len(rows),"parameterized":tuple(n for n,r in rows.items() if r["parameters"])}
