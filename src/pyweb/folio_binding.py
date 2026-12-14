"""Resolve Folio page parameters through explicit trusted resolvers."""
from fastapi import HTTPException
from .page_routes import discover_pages,page_router
def bound_pages(root,*,authorize,bindings,context=None):
    pages={p.name:p for p in discover_pages(root)}
    registry=dict(bindings)
    for name,mapping in registry.items():
        if name not in pages or not isinstance(mapping,dict):raise ValueError("Unknown page binding")
        import re
        params=set(re.findall(r"\{([^}]+)\}",pages[name].path))
        if set(mapping)-params or not all(callable(fn) for fn in mapping.values()):raise ValueError("Invalid resolver")
    def values(request,page,params):
        resolved={}
        for key,fn in registry.get(page.name,{}).items():
            result=fn(request,params[key])
            if result is None:raise HTTPException(404,"Page unavailable",headers={"Cache-Control":"no-store"})
            resolved[key]=result
        extra={} if context is None else dict(context(request,page,params.copy()))
        if "bound" in extra:raise ValueError("Reserved bound context")
        return {**extra,"bound":resolved}
    return page_router(root,authorize=authorize,context=values)
def positive_id(raw):
    if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>19 or not 1<=int(raw)<2**63 or str(int(raw))!=raw:raise HTTPException(404,"Page unavailable")
    return int(raw)
