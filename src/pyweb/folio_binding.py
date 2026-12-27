"""Resolve Folio page parameters through explicit trusted resolvers."""
from fastapi import HTTPException
from .page_routes import discover_pages,page_router
def bound_pages(root,*,authorize,bindings,context=None):
    pages={p.name:p for p in discover_pages(root)}
    if not isinstance(bindings,dict):raise ValueError('Invalid binding registry')
    if not callable(authorize) or context is not None and not callable(context):raise TypeError('Expected page callbacks')
    registry=dict(bindings)
    for name,mapping in registry.items():
        if name not in pages or not isinstance(mapping,dict):raise ValueError("Unknown page binding")
        import re
        params=set(re.findall(r"\{([^}]+)\}",pages[name].path))
        if set(mapping)-params or not all(callable(fn) for fn in mapping.values()):raise ValueError("Invalid resolver")
    registry={name:dict(mapping) for name,mapping in registry.items()}
    from .orm_tools import sync_call
    def values(request,page,params):
        resolved={}
        for key,fn in registry.get(page.name,{}).items():
            result=sync_call(fn,request,params[key])
            if result is None:raise HTTPException(404,"Page unavailable",headers={"Cache-Control":"no-store"})
            resolved[key]=result
        extra={} if context is None else dict(sync_call(context,request,page,params.copy()))
        if "bound" in extra:raise ValueError("Reserved bound context")
        return {**extra,"bound":resolved}
    return page_router(root,authorize=authorize,context=values)
def positive_id(raw):
    if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>19 or not 1<=int(raw)<2**63 or str(int(raw))!=raw:raise HTTPException(404,"Page unavailable")
    return int(raw)

def slug_parameter(raw):
    import re
    if not isinstance(raw,str) or len(raw)>120 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',raw):raise HTTPException(404,'Page unavailable')
    return raw

def uuid_parameter(raw):
    from uuid import UUID
    try:
        if not isinstance(raw,str) or len(raw)!=36:raise ValueError()
        value=UUID(raw)
        if str(value)!=raw:raise ValueError()
    except ValueError:raise HTTPException(404,'Page unavailable') from None
    return value

def date_parameter(raw):
    from .validation_date_interval import parse_date
    try:return parse_date(raw)
    except (ValueError,TypeError):raise HTTPException(404,'Page unavailable') from None

def enum_parameter(choices):
    if not isinstance(choices,(tuple,list)) or not 1<=len(choices)<=100 or any(not isinstance(v,str) or not v or len(v)>120 for v in choices) or len(set(choices))!=len(choices):raise ValueError('Invalid binding choices')
    allowed=frozenset(choices)
    def parse(raw):
        if not isinstance(raw,str) or raw not in allowed:raise HTTPException(404,'Page unavailable')
        return raw
    return parse

def typed_resolver(parse,resolve):
    from .orm_tools import sync_call
    if not callable(parse) or not callable(resolve):raise TypeError('Resolver and parser required')
    def binding(request,raw):
        value=sync_call(parse,raw);result=sync_call(resolve,request,value)
        if result is None:raise HTTPException(404,'Page unavailable',headers={'Cache-Control':'no-store'})
        return result
    return binding

def authorized_resolver(resolve,authorize):
    from .orm_tools import sync_call
    if not callable(resolve) or not callable(authorize):raise TypeError('Resolver and policy required')
    def binding(request,raw):
        result=sync_call(resolve,request,raw)
        if result is None or sync_call(authorize,request,result) is not True:raise HTTPException(404,'Page unavailable',headers={'Cache-Control':'no-store'})
        return result
    return binding

def binding_registry(root,bindings):
    from .page_routes import page_parameters
    pages={p.name:p for p in discover_pages(root)}
    if not isinstance(bindings,dict) or not bindings.keys()<=pages.keys():raise ValueError('Invalid binding registry')
    for name,row in bindings.items():
        if not isinstance(row,dict) or not row.keys()<=set(page_parameters(pages[name])) or any(not callable(fn) for fn in row.values()):raise ValueError('Invalid page binding')
    return {k:dict(v) for k,v in bindings.items()}

def binding_coverage(root,bindings):
    from .page_routes import page_parameters
    rows=binding_registry(root,bindings)
    return {p.name:tuple(n for n in page_parameters(p) if n not in rows.get(p.name,{})) for p in discover_pages(root) if page_parameters(p)}

def require_binding_coverage(root,bindings):
    report=binding_coverage(root,bindings)
    if any(report.values()):raise ValueError('Missing page binding')
    return report

def strict_bound_pages(root,*,authorize,bindings,context=None,require_all=False):
    from .orm_tools import sync_call
    if not callable(authorize) or context is not None and not callable(context) or type(require_all) is not bool:raise ValueError('Invalid page policy')
    rows=binding_registry(root,bindings)
    if require_all:require_binding_coverage(root,rows)
    wrapped={name:{key:typed_resolver(lambda v:v,fn) for key,fn in mapping.items()} for name,mapping in rows.items()}
    return bound_pages(root,authorize=lambda *a:sync_call(authorize,*a) is True,bindings=wrapped,context=None if context is None else lambda *a:sync_call(context,*a))


def integer_parameter(*,minimum=0,maximum=2**63-1):
    if type(minimum) is not int or type(maximum) is not int or not -(2**63)<=minimum<=maximum<2**63:
        raise ValueError("Invalid integer parameter bounds")
    import re
    def parse(raw):
        if not isinstance(raw,str) or len(raw)>20 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)",raw):
            raise HTTPException(404,"Page unavailable",headers={"Cache-Control":"no-store"})
        value=int(raw)
        if str(value)!=raw or not minimum<=value<=maximum:
            raise HTTPException(404,"Page unavailable",headers={"Cache-Control":"no-store"})
        return value
    return parse

def identifier_parameter(*,minimum=1,maximum=80,lowercase=False):
    if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum<=200 or type(lowercase) is not bool:
        raise ValueError("Invalid identifier parameter policy")
    import re
    pattern=re.compile(r"[a-z_][a-z0-9_-]*" if lowercase else r"[A-Za-z_][A-Za-z0-9_-]*")
    def parse(raw):
        if not isinstance(raw,str) or not minimum<=len(raw)<=maximum or not pattern.fullmatch(raw):
            raise HTTPException(404,"Page unavailable",headers={"Cache-Control":"no-store"})
        return raw
    return parse
