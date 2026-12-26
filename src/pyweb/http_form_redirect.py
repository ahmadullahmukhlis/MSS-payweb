"""Explicit local redirects for browser form submissions; no remote destinations."""
import re
from urllib.parse import urlsplit,urlencode
from starlette.responses import RedirectResponse
from collections.abc import Mapping

def form_redirect_path(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or any(ord(c)<=32 or ord(c)>=127 or c in "\\%" for c in value):raise ValueError("Invalid redirect path")
    p=urlsplit(value)
    if p.scheme or p.netloc or p.query or p.fragment or not p.path.startswith("/") or "//" in p.path or any(s in (".","..") for s in p.path.split("/")):raise ValueError("Local path required")
    return p.path

def form_redirect_query(values):
    if values is None:return ()
    if not isinstance(values,(tuple,list)) or len(values)>100:raise ValueError("Invalid query")
    result=[]
    size=0
    for row in values:
        if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError("Expected query pair")
        key,value=row
        if not isinstance(key,str) or not 1<=len(key)<=128 or not isinstance(value,str) or len(value)>2048 or any(ord(c)<32 or ord(c)==127 for c in key+value):raise ValueError("Invalid query pair")
        try:
            if len(value.encode("utf-8"))>2048:raise ValueError("Invalid query pair")
            size+=len(urlencode([(key,value)]))+bool(result)
        except UnicodeError:raise ValueError("Invalid query encoding") from None
        if size>8192:raise ValueError("Query exceeds budget")
        result.append((key,value))
    return tuple(result)

def form_redirect_location(path,query=None):
    path=form_redirect_path(path)
    suffix=urlencode(form_redirect_query(query))
    result=path+("?"+suffix if suffix else "")
    if len(result)>8192:raise ValueError("Redirect exceeds budget")
    return result

def form_redirect_method(method):
    if method not in ("POST","PUT","PATCH","DELETE"):raise ValueError("Expected form write method")
    return method

def form_redirect_headers():
    return {"Cache-Control":"no-store","Referrer-Policy":"no-referrer"}

def form_redirect_response(path,*,method="POST",query=None):
    form_redirect_method(method)
    return RedirectResponse(form_redirect_location(path,query),status_code=303,headers=form_redirect_headers())

def form_redirect_named(request,name,*,query=None,**path_params):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}",name):raise ValueError("Invalid route name")
    # Resolve from the trusted application router without using the Host header.
    path=str(request.app.url_path_for(name,**path_params))
    root=request.scope.get("root_path","").rstrip("/")
    return form_redirect_response(root+path,method=request.method,query=query)

def form_redirect_allowed(path,allowed):
    path=form_redirect_path(path)
    if not isinstance(allowed,(tuple,list)) or not 1<=len(allowed)<=100:raise ValueError("Invalid destination allowlist")
    if path not in tuple(form_redirect_path(v) for v in allowed):raise PermissionError("Redirect destination denied")
    return path

def form_redirect_selected(path,allowed,*,method="POST",query=None):
    return form_redirect_response(form_redirect_allowed(path,allowed),method=method,query=query)

def form_redirect_with_flash(request,flash,path,values,*,query=None):
    # Validate all redirect inputs before writing flash data.
    response=form_redirect_response(path,method=request.method,query=query)
    if not isinstance(values,Mapping) or not values:raise ValueError("Expected flash values")
    flash.put_many(request,values)
    return response
