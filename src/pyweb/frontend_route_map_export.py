from .core_router_versioned_group import _http_route_inventory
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
    for route in _http_route_inventory(app,api_only=True):
        name=route["name"]
        if name not in requested:continue
        if name in result:raise ValueError("Ambiguous route name: "+name)
        supported=set(route["methods"])
        if allowed is not None: supported &= allowed
        result[name]={"path":route["path"],"methods":sorted(supported)}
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

def route_query_pairs(query):
    if not isinstance(query,dict) or len(query)>100:raise ValueError("Invalid query")
    pairs=[]
    for k,v in query.items():
        if not isinstance(k,str) or not k or len(k)>128:raise ValueError("Invalid query key")
        values=v if isinstance(v,(list,tuple)) else [v]
        if len(values)>100:raise ValueError("Too many query values")
        for item in values:
            if type(item) not in (str,int,bool) or len(str(item))>2048:raise ValueError("Invalid query value")
            pairs.append((k,str(item).lower() if type(item) is bool else str(item)))
    return pairs

def route_query_url(app,names,name,parameters,query):
    from urllib.parse import urlencode
    url=route_url(app,names,name,parameters);encoded=urlencode(route_query_pairs(query))
    if len(encoded)>8192:raise ValueError("Query exceeds budget")
    return url+("?"+encoded if encoded else "")

def route_require_methods(routes,required):
    for name,methods in required.items():
        if name not in routes or not set(methods)<=set(routes[name]["methods"]):raise ValueError("Required route method missing")
    return routes

def route_compatibility(previous,current):
    changes=route_changes(previous,current);common=previous.keys()&current.keys()
    return {"removed":changes["removed"],"path_changed":tuple(sorted(k for k in common if previous[k]["path"]!=current[k]["path"])),"methods_removed":{k:tuple(sorted(set(previous[k]["methods"])-set(current[k]["methods"]))) for k in sorted(common) if set(previous[k]["methods"])-set(current[k]["methods"])}}

def route_require_compatible(previous,current):
    report=route_compatibility(previous,current)
    if any(report.values()):raise ValueError("Breaking route changes")
    return report

def route_prefix_inventory(routes,prefix):
    if not isinstance(prefix,str) or not prefix.startswith("/"):raise ValueError("Invalid prefix")
    prefix=prefix.rstrip("/")
    return {k:v for k,v in routes.items() if v["path"]==prefix or v["path"].startswith(prefix+"/")}

def route_parameter_inventory(routes):
    return {k:route_parameters(v["path"]) for k,v in routes.items()}

def route_method_inventory(routes):
    return {method:routes_for_method(routes,method) for method in sorted({m for v in routes.values() for m in v["methods"]})}

def route_require_unique_paths(routes):
    seen=set()
    for row in routes.values():
        for method in row["methods"]:
            key=method,row["path"]
            if key in seen:raise ValueError("Duplicate method and path")
            seen.add(key)
    return routes

def route_release_contract(app,names,previous,required):
    current=route_metadata(app,names)
    route_require_unique_paths(current);route_require_methods(current,required);route_require_compatible(previous,current)
    return {"routes":current,"digest":route_digest(app,names),"methods":route_method_inventory(current)}
