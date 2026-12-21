"""Resolve registered external redirect destinations without accepting user URLs."""
import re
from urllib.parse import urlsplit,urlencode,urlunsplit
from .security_redirect_origin_policy import RedirectPolicy
class RedirectDestinations:
    def __init__(self,policy,destinations):
        if not isinstance(policy,RedirectPolicy) or not isinstance(destinations,dict) or not 1<=len(destinations)<=100:
            raise ValueError("Invalid redirect registry")
        self.destinations={}
        for name,entry in destinations.items():
            if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}",name) or not isinstance(entry,tuple) or len(entry)!=2:
                raise ValueError("Invalid redirect entry")
            url,fields=entry
            p=urlsplit(policy.validate(url))
            if p.query or p.fragment or not re.fullmatch(r"/[A-Za-z0-9_./~-]*",p.path) or "//" in p.path or any(x in (".","..") for x in p.path.split("/")):
                raise ValueError("Invalid fixed destination")
            if not isinstance(fields,tuple) or len(fields)>20 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) for k in fields) or len(set(fields))!=len(fields):
                raise ValueError("Invalid query allowlist")
            self.destinations[name]=(p,fields)
    def resolve(self,name,params=None):
        if not isinstance(name,str) or name not in self.destinations:
            raise ValueError("Unknown redirect destination")
        p,fields=self.destinations[name]
        params={} if params is None else params
        if not isinstance(params,dict) or not params.keys()<=set(fields) or any(not isinstance(v,str) or len(v)>512 or any(ord(c)<32 or ord(c)==127 for c in v) for v in params.values()):
            raise ValueError("Invalid redirect parameters")
        query=urlencode([(k,params[k]) for k in fields if k in params])
        if len(query)>2048: raise ValueError("Redirect query too large")
        return urlunsplit(p._replace(query=query))


def redirect_catalog(registry):
    if not isinstance(registry,RedirectDestinations):raise TypeError('Expected destinations')
    return tuple(sorted(registry.destinations))


def redirect_allowed_fields(registry,name):
    if name not in redirect_catalog(registry):raise ValueError('Unknown destination')
    return registry.destinations[name][1]


def redirect_parameter_schema(registry,name,params,*,required=()):
    fields=redirect_allowed_fields(registry,name)
    if not isinstance(required,(list,tuple)) or not set(required)<=set(fields) or not isinstance(params,dict) or not set(required)<=params.keys():raise ValueError('Missing redirect parameters')
    registry.resolve(name,params)
    return dict(params)


def redirect_destination_response(registry,name,params=None,*,status=303):
    from starlette.responses import RedirectResponse
    if type(status) is not int or status not in (302,303,307,308):raise ValueError('Invalid redirect status')
    return RedirectResponse(registry.resolve(name,params),status_code=status,headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer'})


def redirect_authorized(registry,name,params=None,*,actor,authorize,status=303):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True:raise PermissionError('Redirect denied')
    return redirect_destination_response(registry,name,params,status=status)


def redirect_catalog_subset(registry,names,policy):
    if not isinstance(names,(list,tuple)) or not names or len(names)!=len(set(names)) or not set(names)<=set(redirect_catalog(registry)):raise ValueError('Invalid selection')
    return RedirectDestinations(policy,{k:(registry.resolve(k),redirect_allowed_fields(registry,k)) for k in names})


def redirect_registry_merge(policy,*registries):
    if not 1<=len(registries)<=16:raise ValueError('Invalid registry count')
    rows={}
    for registry in registries:
        for name in redirect_catalog(registry):
            if name in rows:raise ValueError('Duplicate destination')
            rows[name]=(registry.resolve(name),redirect_allowed_fields(registry,name))
    return RedirectDestinations(policy,rows)


def redirect_registry_changes(before,after):
    a,b=map(lambda v:set(redirect_catalog(v)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'changed':tuple(sorted(k for k in a&b if before.destinations[k]!=after.destinations[k]))}


def redirect_dependency(registry,name,*,required=()):
    from fastapi import Request,HTTPException
    redirect_allowed_fields(registry,name)
    async def dependency(request:Request):
        pairs=request.query_params.multi_items()
        if len(pairs)>20 or len(dict(pairs))!=len(pairs):raise HTTPException(400,'Invalid redirect parameters')
        try:return redirect_destination_response(registry,name,redirect_parameter_schema(registry,name,dict(pairs),required=required))
        except ValueError:raise HTTPException(400,'Invalid redirect parameters') from None
    return dependency


def redirect_catalog_report(registry):
    return {k:{'fields':redirect_allowed_fields(registry,k)} for k in redirect_catalog(registry)}
