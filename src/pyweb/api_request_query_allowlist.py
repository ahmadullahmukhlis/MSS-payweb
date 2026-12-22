from fastapi import Request,HTTPException
from itertools import islice
def _names(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected parameter names")
    names=tuple(islice(values,257))
    if len(names)>256 or any(not isinstance(n,str) or not 1<=len(n)<=128 or any(ord(c)<32 or ord(c)==127 for c in n) for n in names):raise ValueError("Invalid parameter names")
    return frozenset(names)
def query_policy(*,allowed,repeatable=(),required=(),max_items=256,max_value_length=4096):
    allowed,repeatable,required=map(_names,(allowed,repeatable,required))
    if not repeatable<=allowed or not required<=allowed or type(max_items) is not int or not 1<=max_items<=1024 or type(max_value_length) is not int or not 0<=max_value_length<=65536:raise ValueError("Invalid query policy")
    async def validate(request:Request):
        seen=set()
        for i,(key,value) in enumerate(request.query_params.multi_items(),1):
            if i>max_items or len(value)>max_value_length or key not in allowed or (key in seen and key not in repeatable):raise HTTPException(400,"Unexpected query parameter")
            seen.add(key)
        if not required<=seen:raise HTTPException(400,"Missing query parameter")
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

def query_inventory(params,*,maximum=256):
    if type(maximum) is not int or not 1<=maximum<=1024: raise ValueError("Invalid budget")
    rows=tuple(islice(params.multi_items(),maximum+1))
    if len(rows)>maximum: raise HTTPException(400,"Too many query parameters")
    return rows

def query_unknown(params,allowed):
    allowed=_names(allowed)
    return tuple(dict.fromkeys(k for k,_ in query_inventory(params) if k not in allowed))

def query_missing(params,required):
    required=_names(required)
    seen={k for k,_ in query_inventory(params)}
    return tuple(sorted(required-seen))

def query_select(params,names):
    names=_names(names)
    return tuple((k,v) for k,v in query_inventory(params) if k in names)

def query_without(params,names):
    names=_names(names)
    return tuple((k,v) for k,v in query_inventory(params) if k not in names)

def query_decimal(params,name,default=None,*,minimum=None,maximum=None):
    from decimal import Decimal,InvalidOperation
    import re
    raw=single_value(params,name)
    if raw is None: return default
    try:
        if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?",raw): raise ValueError
        value=Decimal(raw)
        if (minimum is not None and value<Decimal(str(minimum))) or (maximum is not None and value>Decimal(str(maximum))): raise ValueError
        return value
    except (ValueError,InvalidOperation): raise HTTPException(400,"Invalid decimal parameter") from None

def query_csv(params,name,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid CSV budget")
    raw=single_value(params,name)
    if raw is None: return ()
    if len(raw)>8192: raise HTTPException(400,"Invalid CSV parameter")
    rows=tuple(v.strip() for v in raw.split(",",maximum))
    if len(rows)>maximum or any(not v for v in rows) or len(set(rows))!=len(rows): raise HTTPException(400,"Invalid CSV parameter")
    return rows

def query_ip(params,name,default=None):
    from ipaddress import ip_address
    raw=single_value(params,name)
    if raw is None: return default
    try:
        if len(raw)>64 or "%" in raw: raise ValueError
        return ip_address(raw)
    except ValueError: raise HTTPException(400,"Invalid IP parameter") from None

def query_page(params,*,default_size=20,maximum_size=100):
    if type(default_size) is not int or type(maximum_size) is not int or not 1<=default_size<=maximum_size<=1000: raise ValueError("Invalid page policy")
    return {"page":int_parameter(params,"page",1,minimum=1),"per_page":int_parameter(params,"per_page",default_size,minimum=1,maximum=maximum_size)}

def query_encode(params,*,allowed):
    from urllib.parse import urlencode
    return urlencode(query_select(params,allowed))

def query_raw_budget(scope,*,maximum=8192):
    if type(maximum) is not int or not 1<=maximum<=65536:raise ValueError("Invalid query budget")
    raw=scope.get("query_string",b"")
    if not isinstance(raw,bytes) or len(raw)>maximum:raise HTTPException(400,"Query exceeds budget")
    return raw

def query_field_limits(limits):
    if not isinstance(limits,dict) or len(limits)>256:raise ValueError("Invalid limits")
    _names(limits)
    if any(type(v) is not int or not 1<=v<=65536 for v in limits.values()):raise ValueError("Invalid field limit")
    return dict(limits)

def query_enforce_limits(params,limits):
    limits=query_field_limits(limits)
    for k,v in query_inventory(params):
        if k in limits and len(v.encode())>limits[k]:raise HTTPException(400,"Query value exceeds budget")
    return params

def query_presence_groups(groups):
    if not isinstance(groups,(list,tuple)) or len(groups)>100:raise ValueError("Invalid groups")
    result=tuple(_names(group) for group in groups)
    if any(len(group)<2 for group in result):raise ValueError("Group requires multiple fields")
    return result

def query_require_together(params,groups):
    seen={k for k,_ in query_inventory(params)}
    if any(seen&group and not group<=seen for group in query_presence_groups(groups)):raise HTTPException(400,"Incomplete query group")
    return params

def query_exclude_together(params,groups):
    seen={k for k,_ in query_inventory(params)}
    if any(len(seen&group)>1 for group in query_presence_groups(groups)):raise HTTPException(400,"Conflicting query parameters")
    return params

def query_contract_dependency(*,allowed,repeatable=(),required=(),limits=None,together=(),exclusive=(),max_bytes=8192):
    allowed=_names(allowed);limits=query_field_limits(limits or {});together=query_presence_groups(together);exclusive=query_presence_groups(exclusive)
    if not limits.keys()<=allowed or any(not group<=allowed for group in (*together,*exclusive)):raise ValueError("Unknown contract field")
    validate=query_policy(allowed=allowed,repeatable=repeatable,required=required)
    async def dependency(request:Request):
        query_raw_budget(request.scope,maximum=max_bytes)
        params=await validate(request)
        query_enforce_limits(params,limits);query_require_together(params,together);query_exclude_together(params,exclusive)
        return params
    return dependency

def query_normalized_pairs(params,*,allowed):
    return tuple(sorted(query_select(params,allowed),key=lambda row:row[0]))

def query_fingerprint(params,*,allowed):
    import hashlib,json
    return hashlib.sha256(json.dumps(query_normalized_pairs(params,allowed=allowed),separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def query_redacted_report(params,*,allowed):
    from collections import Counter
    rows=query_select(params,allowed)
    return {"pairs":len(rows),"counts":dict(Counter(k for k,_ in rows)),"bytes":sum(len(v.encode()) for _,v in rows)}
