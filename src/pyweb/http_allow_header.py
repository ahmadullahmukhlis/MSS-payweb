import re
def allow_header(methods):
    if isinstance(methods,(str,bytes)): raise TypeError("Expected method collection")
    result=set()
    from itertools import islice
    methods = tuple(islice(methods, 129))
    if len(methods) > 128:
        raise ValueError('Method inventory exceeds limit')
    for method in methods:
        if not isinstance(method,str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}",method):
            raise ValueError("Invalid method")
        result.add(method)
    return ", ".join(sorted(result))

def parse_allow(value):
    if not isinstance(value,str) or len(value)>8192: raise ValueError('Invalid Allow header')
    if any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):
        raise ValueError("Invalid Allow header")
    fields=value.split(",")
    if len(fields)>128:
        raise ValueError("Method inventory exceeds limit")
    raw=tuple(v.strip(" \t") for v in fields if v.strip(" \t"))
    return tuple(allow_header(raw).split(", ")) if raw else ()

def allows_method(value,method):
    allow_header([method])
    return method in parse_allow(value)

def require_method(value,method):
    if not allows_method(value,method):
        from fastapi import HTTPException
        raise HTTPException(405,'Method not allowed',headers={'Allow':allow_header(parse_allow(value))})
    return method

def with_head(methods):
    normalized=set(parse_allow(allow_header(methods)))
    if 'GET' in normalized: normalized.add('HEAD')
    return allow_header(normalized)

def with_options(methods):
    return allow_header(set(parse_allow(allow_header(methods)))|{"OPTIONS"})

def allow_union(*headers):
    if len(headers)>32: raise ValueError('Too many headers')
    return allow_header(set(m for header in headers for m in parse_allow(header)))

def allow_intersection(*headers):
    if not 1<=len(headers)<=32: raise ValueError('Invalid headers')
    return allow_header(set.intersection(*(set(parse_allow(h)) for h in headers)))

def allow_without(value,*methods):
    excluded=set(parse_allow(allow_header(methods)))
    return allow_header(set(parse_allow(value))-excluded)

def allow_difference(before,after):
    a,b=map(lambda h:set(parse_allow(h)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def options_response(methods):
    from starlette.responses import Response
    return Response(status_code=204,headers={'Allow':with_options(parse_allow(with_head(methods)))})

def allow_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError("Invalid headers")
    return allow_union(*rows)

def allow_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return allow_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"allow")

def allow_report(value,method):
    normalized=allow_header(parse_allow(value))
    return {"method":method,"allowed":allows_method(normalized,method),"methods":parse_allow(normalized)}

def allow_require_all(value,methods):
    required=parse_allow(allow_header(methods))
    if any(not allows_method(value,m) for m in required): raise ValueError("Missing allowed methods")
    return required

def allow_policy(methods,*,implicit_head=True,options=False):
    if type(implicit_head) is not bool or type(options) is not bool: raise ValueError("Invalid policy")
    value=with_head(methods) if implicit_head else allow_header(methods)
    return with_options(parse_allow(value)) if options else value

def allow_apply(response,methods,*,implicit_head=True,options=False):
    response.headers["Allow"]=allow_policy(methods,implicit_head=implicit_head,options=options)
    return response

def allow_method_response(method,methods,*,implicit_head=True,options=False):
    from starlette.responses import Response
    value=allow_policy(methods,implicit_head=implicit_head,options=options)
    if allows_method(value,method): return None
    return Response(status_code=405,headers={"Allow":value})

def allow_dependency(methods,*,implicit_head=True,options=False):
    from fastapi import Request
    value=allow_policy(methods,implicit_head=implicit_head,options=options)
    def dependency(request:Request): return require_method(value,request.method)
    return dependency

def allow_route_inventory(routes,*,include_mounts=False):
    """Inspect route templates without dispatching requests or executing handlers."""
    from itertools import islice
    if type(include_mounts) is not bool:
        raise ValueError("Invalid route inventory policy")
    result={}
    count=0

    def visit(items,prefix,ancestors,depth):
        nonlocal count
        if depth>16:
            raise ValueError("Route nesting exceeds limit")
        for route in islice(items,1001):
            count+=1
            if count>1000:
                raise ValueError("Route budget exceeded")
            if id(route) in ancestors:
                raise ValueError("Cyclic route inventory")
            path=getattr(route,"path",None)
            methods=getattr(route,"methods",None)
            if not isinstance(path,str):
                continue
            full=prefix+path
            if methods is not None:
                if len(full)>4096 or not full.startswith("/"):
                    raise ValueError("Invalid route path")
                result[full]=allow_union(result.get(full,""),allow_header(methods))
            elif include_mounts:
                children=getattr(route,"routes",None)
                if children is not None:
                    visit(children,full.rstrip("/"),ancestors|{id(route)},depth+1)
    visit(routes,"",set(),0)
    return result

def allow_route_report(routes,path,method):
    values=allow_route_inventory(routes)
    if path not in values: return {"exists":False,"allowed":False,"methods":()}
    return {"exists":True,**allow_report(values[path],method)}

def allow_inventory_policy(expected):
    if not isinstance(expected,dict) or len(expected)>1000 or any(not isinstance(k,str) or not k.startswith('/') for k in expected):raise ValueError('Invalid routes')
    return {k:allow_header(v) for k,v in expected.items()}

def allow_inventory_diff(routes,expected,*,include_mounts=False):
    a=allow_inventory_policy(expected);b=allow_route_inventory(routes,include_mounts=include_mounts)
    return {'missing':tuple(sorted(a.keys()-b.keys())),'unexpected':tuple(sorted(b.keys()-a.keys())),'changed':{k:allow_difference(a[k],b[k]) for k in a.keys()&b.keys() if a[k]!=b[k]}}

def allow_inventory_require(routes,expected,*,include_mounts=False):
    row=allow_inventory_diff(routes,expected,include_mounts=include_mounts)
    if any(row.values()):raise RuntimeError('Route method contract mismatch')
    return True

def allow_inventory_digest(expected):
    import hashlib,json
    return hashlib.sha256(json.dumps(allow_inventory_policy(expected),sort_keys=True).encode()).hexdigest()

def allow_route_methods(routes,path):
    return parse_allow(allow_route_inventory(routes).get(path,''))

def allow_route_paths(routes,method):
    allow_header([method])
    return tuple(k for k,v in allow_route_inventory(routes).items() if allows_method(v,method))

def allow_route_method_counts(routes):
    from collections import Counter
    return dict(Counter(m for v in allow_route_inventory(routes).values() for m in parse_allow(v)))

def allow_route_require_methods(routes,path,methods):
    rows=allow_route_inventory(routes)
    if path not in rows:raise LookupError('Route missing')
    return allow_require_all(rows[path],methods)

def allow_route_forbid_methods(routes,path,methods):
    rows=allow_route_inventory(routes)
    if path not in rows:raise LookupError('Route missing')
    if allow_intersection(rows[path],allow_header(methods)):raise ValueError('Forbidden method')
    return True

def allow_route_release_report(routes,expected,*,include_mounts=False):
    row=allow_inventory_diff(routes,expected,include_mounts=include_mounts)
    return {'ready':not any(row.values()),**row}
