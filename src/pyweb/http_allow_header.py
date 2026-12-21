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
