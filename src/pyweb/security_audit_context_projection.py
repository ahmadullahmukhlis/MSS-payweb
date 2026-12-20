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
