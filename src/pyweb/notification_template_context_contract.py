"""Validate scalar template context before using the existing catalog."""
from dataclasses import dataclass
from math import isfinite
from .notification_template_catalog import NotificationCatalog

@dataclass(frozen=True)
class ContextField:
    kind: type = str
    required: bool = True
    max_bytes: int = 1024

def render_checked(catalog,name,locale,context,fields,*,max_output_bytes=16384):
    if not isinstance(catalog,NotificationCatalog) or type(max_output_bytes) is not int or not 1<=max_output_bytes<=400000:
        raise ValueError("Invalid render policy")
    if not isinstance(fields,dict) or len(fields)>64 or not isinstance(context,dict):
        raise ValueError("Invalid context policy")
    for key,rule in fields.items():
        if not isinstance(key,str) or not key.isidentifier() or not isinstance(rule,ContextField) or rule.kind not in (str,int,float,bool) or type(rule.required) is not bool or type(rule.max_bytes) is not int or not 1<=rule.max_bytes<=16384:
            raise ValueError("Invalid field contract")
    if not context.keys()<=fields.keys() or any(r.required and k not in context for k,r in fields.items()):
        raise ValueError("Context field mismatch")
    for key,value in context.items():
        rule=fields[key]
        if type(value) is not rule.kind or (type(value) is float and not isfinite(value)):
            raise ValueError("Invalid context value")
        if type(value) is int and abs(value)>2**53-1:
            raise ValueError("Integer outside safe range")
        if len(str(value).encode("utf-8"))>rule.max_bytes:
            raise ValueError("Context value too large")
    rendered=catalog.render(name,locale,context)
    if len(rendered.encode("utf-8"))>max_output_bytes:
        raise ValueError("Output byte budget exceeded")
    return rendered
