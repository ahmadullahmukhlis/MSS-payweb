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

def context_contract(fields):
    if not isinstance(fields,dict) or len(fields)>64:raise ValueError("Invalid context contract")
    for key,rule in fields.items():
        if not isinstance(key,str) or not key.isidentifier() or not isinstance(rule,ContextField) or rule.kind not in (str,int,float,bool) or type(rule.required) is not bool or type(rule.max_bytes) is not int or not 1<=rule.max_bytes<=16384:raise ValueError("Invalid field")
    return dict(fields)

def context_registry(contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=1000 or any(not isinstance(k,str) or not k for k in contracts):raise ValueError("Invalid template contracts")
    return {k:context_contract(v) for k,v in contracts.items()}

def context_validate(context,fields):
    fields=context_contract(fields)
    if not isinstance(context,dict) or not context.keys()<=fields.keys() or any(v.required and k not in context for k,v in fields.items()):raise ValueError("Context mismatch")
    for k,v in context.items():
        rule=fields[k]
        if type(v) is not rule.kind or type(v) is float and not isfinite(v) or type(v) is int and abs(v)>2**53-1 or len(str(v).encode())>rule.max_bytes:raise ValueError("Invalid context value")
    return dict(context)

def context_defaults(fields,context,defaults):
    fields=context_contract(fields)
    if not isinstance(defaults,dict) or not isinstance(context,dict) or not defaults.keys()<=fields.keys():raise ValueError("Invalid defaults")
    return context_validate({**defaults,**context},fields)

def context_render_named(catalog,registry,name,locale,context,*,maximum=16384):
    registry=context_registry(registry)
    if name not in registry:raise KeyError(name)
    return render_checked(catalog,name,locale,context_validate(context,registry[name]),registry[name],max_output_bytes=maximum)

def context_render_batch(catalog,registry,entries,*,maximum=100,max_bytes=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100 or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid batch limits")
    registry=context_registry(registry);rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,dict) or set(r)!={"name","locale","context"} for r in rows):raise ValueError("Invalid render batch")
    for row in rows:context_validate(row["context"],registry[row["name"]])
    output=[];size=0
    for row in rows:
        result=context_render_named(catalog,registry,**row);size+=len(result.encode())
        if size>max_bytes:raise ValueError("Output budget exceeded")
        output.append(result)
    return tuple(output)

def context_authorized_render(catalog,registry,name,locale,context,*,actor,authorize,maximum=16384):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,locale) is not True:raise PermissionError("Template denied")
    return context_render_named(catalog,registry,name,locale,context,maximum=maximum)

def context_contract_document(fields):
    return {k:{"kind":v.kind.__name__,"required":v.required,"max_bytes":v.max_bytes} for k,v in context_contract(fields).items()}

def context_contract_load(document):
    if not isinstance(document,dict):raise ValueError("Invalid document")
    kinds={k.__name__:k for k in (str,int,float,bool)}
    result={}
    for key,row in document.items():
        if not isinstance(row,dict) or set(row)!={"kind","required","max_bytes"} or row["kind"] not in kinds:raise ValueError("Invalid field document")
        result[key]=ContextField(kinds[row["kind"]],row["required"],row["max_bytes"])
    return context_contract(result)

def context_registry_report(registry):
    return {k:context_contract_document(v) for k,v in context_registry(registry).items()}
