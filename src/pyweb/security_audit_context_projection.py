"""Project explicitly approved scalar fields for application security audit logs."""
from math import isfinite
from .security_sensitive_field_redaction import redact
SENSITIVE=("password","password_hash","authorization","token","secret","cookie","api_key","access_token","refresh_token")
def audit_context(context,allowed,*,maximum_bytes=4096):
    if not isinstance(context,dict) or not isinstance(allowed,(tuple,list)) or len(allowed)>64 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=65536:
        raise ValueError("Invalid audit policy")
    if any(not isinstance(k,str) or not 1<=len(k)<=128 or any(ord(c)<33 or ord(c)>126 for c in k) for k in allowed) or len(set(allowed))!=len(allowed):
        raise ValueError("Invalid audit fields")
    out={}
    for key in allowed:
        if key not in context: continue
        if key.casefold() in SENSITIVE:
            out[key]="[REDACTED]"
            continue
        value=context[key]
        if type(value) not in (str,int,float,bool,type(None)) or (type(value) is float and not isfinite(value)) or (type(value) is int and abs(value)>2**53-1):
            raise ValueError("Invalid scalar audit field")
        if type(value) is str and any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid audit text")
        out[key]=value
    result=redact(out,fields=SENSITIVE)
    import json
    if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))>maximum_bytes:
        raise ValueError("Audit byte budget exceeded")
    return result


def audit_fields(fields):
    if not isinstance(fields,(list,tuple)) or len(fields)>64 or any(not isinstance(k,str) or not 1<=len(k)<=128 or any(ord(c)<33 or ord(c)>126 for c in k) for k in fields) or len(set(fields))!=len(fields): raise ValueError('Invalid audit fields')
    return tuple(fields)


def audit_required(context,allowed,required,**limits):
    fields=audit_fields(allowed);required=audit_fields(required)
    if not set(required)<=set(fields) or not isinstance(context,dict) or not set(required)<=context.keys(): raise ValueError('Missing audit fields')
    return audit_context(context,fields,**limits)


def audit_json(context,allowed,**limits):
    import json
    return json.dumps(audit_context(context,allowed,**limits),ensure_ascii=False,allow_nan=False,separators=(',',':'))


def audit_record(action,context,allowed,*,clock,maximum_bytes=4096):
    import json
    if not isinstance(action,str) or not 1<=len(action)<=100 or not action.isascii() or not all(c.isalnum() or c in '._-' for c in action) or not callable(clock): raise ValueError('Invalid audit action')
    now=clock()
    if type(now) is not int or not 0<=now<=253402300799: raise ValueError('Invalid audit clock')
    record={'action':action,'at':now,'context':audit_context(context,allowed,maximum_bytes=maximum_bytes)}
    if len(json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())>maximum_bytes: raise ValueError('Audit budget exceeded')
    return record


def audit_records(records,allowed,*,maximum=100,maximum_bytes=4096):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid record count')
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError('Audit record count exceeded')
    return tuple(audit_context(r,allowed,maximum_bytes=maximum_bytes) for r in rows)


def audit_projector(allowed,*,maximum_bytes=4096):
    fields=audit_fields(allowed)
    return lambda context:audit_context(context,fields,maximum_bytes=maximum_bytes)


def audit_context_merge(left,right,allowed,**limits):
    if not isinstance(left,dict) or not isinstance(right,dict) or left.keys()&right.keys(): raise ValueError('Audit context collision')
    return audit_context({**left,**right},allowed,**limits)


def audit_renamed(context,aliases,**limits):
    if not isinstance(aliases,dict): raise ValueError('Invalid aliases')
    fields=audit_fields(list(aliases));names=audit_fields(list(aliases.values()));rows=audit_context(context,fields,**limits)
    return audit_context({aliases[k]:v for k,v in rows.items()},names,**limits)


def audit_context_size(context,allowed,**limits):
    return len(audit_json(context,allowed,**limits).encode())


def emit_audit(sink,action,context,allowed,*,clock,maximum_bytes=4096):
    from .orm_tools import sync_call
    if not callable(sink): raise TypeError('Expected audit sink')
    record=audit_record(action,context,allowed,clock=clock,maximum_bytes=maximum_bytes)
    sync_call(sink,record)
    return record
