from fastapi import Request,HTTPException

def query_policy(*,allowed,repeatable=()):
    allowed=frozenset(allowed)
    repeatable=frozenset(repeatable)
    if not repeatable<=allowed:raise ValueError("Unknown repeatable parameters")
    async def validate(request:Request):
        seen=set()
        for key,value in request.query_params.multi_items():
            if key not in allowed or (key in seen and key not in repeatable):raise HTTPException(400,"Unexpected query parameter")
            seen.add(key)
        return request.query_params
    return validate

def query_values(params,name,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid limit")
    values=params.getlist(name)
    if len(values)>maximum:raise HTTPException(400,"Too many parameter values")
    return values

def single_value(params,name,default=None):
    values=query_values(params,name,1)
    return values[0] if values else default

def required_value(params,name):
    value=single_value(params,name)
    if value is None or not value.strip():raise HTTPException(400,"Missing parameter")
    return value

def int_parameter(params,name,default=None,*,minimum=0,maximum=2147483647):
    import re
    value=single_value(params,name)
    if value is None:return default
    if not re.fullmatch(r"-?[0-9]{1,12}",value) or not minimum<=int(value)<=maximum:raise HTTPException(400,"Invalid integer parameter")
    return int(value)

def bool_parameter(params,name,default=None):
    value=single_value(params,name)
    if value is None:return default
    if value not in ("true","false","1","0"):raise HTTPException(400,"Invalid boolean parameter")
    return value in ("true","1")

def choice_parameter(params,name,choices,default=None):
    value=single_value(params,name,default)
    if value not in choices:raise HTTPException(400,"Invalid parameter choice")
    return value

def date_parameter(params,name,default=None):
    from datetime import date
    import re
    value=single_value(params,name)
    if value is None:return default
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value):raise ValueError
        return date.fromisoformat(value)
    except ValueError:raise HTTPException(400,"Invalid date parameter") from None

def uuid_parameter(params,name,default=None):
    from uuid import UUID
    value=single_value(params,name)
    if value is None:return default
    try:
        result=UUID(value)
        if str(result)!=value.lower():raise ValueError
        return result
    except ValueError:raise HTTPException(400,"Invalid UUID parameter") from None

def unique_list_parameter(params,name,maximum=100):
    values=query_values(params,name,maximum)
    if any(not value for value in values) or len(set(values))!=len(values):raise HTTPException(400,"Invalid list parameter")
    return tuple(values)

def bounded_text_parameter(params,name,maximum=256,default=None):
    if type(maximum) is not int or not 1<=maximum<=8192:raise ValueError("Invalid text budget")
    value=single_value(params,name)
    if value is None:return default
    if len(value.encode("utf-8"))>maximum or any(ord(c)<32 or ord(c)==127 for c in value):raise HTTPException(400,"Invalid text parameter")
    return value
