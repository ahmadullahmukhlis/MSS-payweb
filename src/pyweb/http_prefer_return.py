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

def preference_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return parse_return_headers(v.decode("ascii") for k,v in rows if k.lower()==b"prefer")

def preference_dependency(*,default="representation"):
    from fastapi import Request,HTTPException
    resolve_return("",default=default)
    def dependency(request:Request):
        try: return parse_return_headers(request.headers.getlist("Prefer")) or default
        except ValueError: raise HTTPException(400,"Invalid return preference") from None
    return dependency

def preference_supported(value,allowed):
    if not isinstance(allowed,(list,tuple)) or not allowed or any(v not in ("minimal","representation") for v in allowed): raise ValueError("Invalid preference policy")
    requested=prefer_return(value)
    return requested is None or requested in allowed

def preference_require(value,allowed,*,default="representation"):
    selected=resolve_return(value,default=default)
    if not preference_supported("return="+selected,allowed): raise ValueError("Unsupported preference")
    return selected

def preference_callback(value,render,*,minimal_status=204,representation_status=200):
    from .orm_tools import sync_call
    if not callable(render): raise TypeError("Expected renderer")
    if prefers_minimal(value): return minimal_response(status=minimal_status)
    return preferred_response(value,sync_call(render),minimal_status=minimal_status,representation_status=representation_status)

def preference_create(value,render,*,location):
    from .orm_tools import sync_call
    if not callable(render): raise TypeError("Expected renderer")
    minimal=minimal_response(status=201,location=location)
    if prefers_minimal(value): return minimal
    response=preferred_response(value,sync_call(render),representation_status=201)
    response.headers["Location"]=minimal.headers["Location"]
    return response

def preference_update(value,render):
    return preference_callback(value,render,minimal_status=204,representation_status=200)

def preference_delete(value,render):
    return preference_callback(value,render,minimal_status=204,representation_status=200)

def preference_applied_value(response):
    raw=response.headers.get("Preference-Applied")
    return prefer_return(raw) if raw is not None else None

def preference_response_report(response):
    return {"status":response.status_code,"applied":preference_applied_value(response),"varies":any(v.strip().lower() in ("prefer","*") for v in response.headers.get("Vary","").split(","))}


async def async_preference_callback(value, render, *, minimal_status=204, representation_status=200):
    """Resolve a return preference before invoking a sync or async renderer."""
    from inspect import isawaitable
    if not callable(render):
        raise TypeError("Expected renderer")
    preference = prefer_return(value)
    if preference == "minimal":
        return minimal_response(status=minimal_status)
    if representation_status not in (200,201,202):
        raise ValueError("Invalid representation status")
    data = render()
    if isawaitable(data):
        data = await data
    return preferred_response(value, data, minimal_status=minimal_status,
                              representation_status=representation_status)


async def async_preference_create(value, render, *, location):
    minimal = minimal_response(status=201,location=location)
    response = await async_preference_callback(value,render,minimal_status=201,representation_status=201)
    response.headers["Location"] = minimal.headers["Location"]
    return response
