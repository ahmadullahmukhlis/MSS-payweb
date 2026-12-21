def prefer_return(value):
    if not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid Prefer header")
    result=None
    for item in value.split(","):
        name,sep,arg=item.strip().partition("=")
        if name.strip().lower()!="return": continue
        arg=arg.strip().lower()
        if not sep or arg not in ("minimal","representation") or result is not None:
            raise ValueError("Invalid or duplicate return preference")
        result=arg
    return result

def parse_return_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected header inventory')
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid header inventory')
    return prefer_return(','.join(rows))

def resolve_return(value,*,default='representation'):
    if default not in ('minimal','representation'): raise ValueError('Invalid default')
    return prefer_return(value) or default

def prefers_minimal(value):
    return prefer_return(value)=='minimal'

def prefers_representation(value):
    return prefer_return(value)=='representation'

def preference_header(value):
    if value not in ('minimal','representation'): raise ValueError('Invalid preference')
    return 'return='+value

def preference_applied(response,value):
    response.headers['Preference-Applied']=preference_header(value)
    from .http_response_vary_policy import vary
    return vary(response,'Prefer')

def minimal_response(*,status=204,location=None):
    from starlette.responses import Response
    if status not in (200,201,202,204): raise ValueError('Invalid minimal response status')
    headers={}
    if location is not None:
        if not isinstance(location,str) or not location.startswith('/') or location.startswith('//') or '\\' in location or any(ord(c)<33 or ord(c)>126 for c in location): raise ValueError('Invalid location')
        headers['Location']=location
    return preference_applied(Response(status_code=status,headers=headers),'minimal')

def representation_response(data,*,status=200):
    from starlette.responses import JSONResponse
    if status not in (200,201,202): raise ValueError('Invalid representation status')
    return preference_applied(JSONResponse(data,status_code=status),'representation')

def preferred_response(value,data,*,minimal_status=204,representation_status=200):
    preference=prefer_return(value)
    if preference=='minimal': return minimal_response(status=minimal_status)
    if preference=='representation': return representation_response(data,status=representation_status)
    from starlette.responses import JSONResponse
    from .http_response_vary_policy import vary
    return vary(JSONResponse(data,status_code=representation_status),'Prefer')

def return_decision(value,*,default='representation'):
    requested=prefer_return(value)
    return {'requested':requested,'selected':resolve_return(value,default=default),'explicit':requested is not None}
