import re
def allow_header(methods):
    if isinstance(methods,str): raise TypeError("Expected method collection")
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
    if not value.strip(): return ()
    raw=tuple(v.strip() for v in value.split(','))
    return tuple(allow_header(raw).split(', '))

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
    return allow_header((*parse_allow(allow_header(methods)),'OPTIONS'))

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

def allow_route_inventory(routes):
    from itertools import islice
    rows=tuple(islice(routes,1001))
    if len(rows)>1000: raise ValueError("Route budget exceeded")
    result={}
    for route in rows:
        path=getattr(route,"path",None);methods=getattr(route,"methods",None)
        if not isinstance(path,str) or methods is None: continue
        result[path]=allow_union(result.get(path,""),allow_header(methods))
    return result

def allow_route_report(routes,path,method):
    values=allow_route_inventory(routes)
    if path not in values: return {"exists":False,"allowed":False,"methods":()}
    return {"exists":True,**allow_report(values[path],method)}
