from starlette.responses import RedirectResponse

def redirect_to(request,name,*,parameters=None,status=303):
    path=redirect_named_path(request,name,parameters=parameters)
    return RedirectResponse(path,status_code=redirect_status(status),headers={"Cache-Control":"no-store"})

def redirect_status(status):
    if type(status) is not int or status not in (302,303,307,308): raise ValueError("Invalid redirect status")
    return status

def redirect_local_path(path):
    from urllib.parse import urlsplit,unquote
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or "\\" in path or any(ord(c)<32 or ord(c)==127 for c in path): raise ValueError("Unsafe redirect")
    if len(path)>8192:raise ValueError("Redirect exceeds budget")
    try:
        path.encode("utf-8")
        parsed=urlsplit(path);decoded=unquote(parsed.path,errors="strict")
    except UnicodeError:raise ValueError("Unsafe redirect") from None
    if parsed.scheme or parsed.netloc or decoded.startswith("//") or "\\" in decoded or any(ord(c)<32 or ord(c)==127 for c in decoded): raise ValueError("Unsafe redirect")
    return path

def redirect_parameters(parameters):
    if parameters is None: return {}
    if not isinstance(parameters,dict) or len(parameters)>50 or any(not isinstance(k,str) or not k.isidentifier() or type(v) not in (str,int) or isinstance(v,str) and (len(v)>1000 or any(ord(c)<32 or ord(c)==127 for c in v)) for k,v in parameters.items()): raise ValueError("Invalid route parameters")
    return dict(parameters)

def redirect_named_path(request,name,*,parameters=None):
    if not isinstance(name,str) or not name or len(name)>200: raise ValueError("Invalid route name")
    path=redirect_local_path(str(request.app.url_path_for(name,**redirect_parameters(parameters))))
    if "?" in path or "#" in path:raise ValueError("Route path contains query or fragment")
    return path

def redirect_query(path,query):
    from urllib.parse import urlencode,urlsplit,urlunsplit
    p=urlsplit(redirect_local_path(path))
    if p.query or p.fragment or not isinstance(query,dict) or len(query)>100 or any(not isinstance(k,str) or type(v) not in (str,int) for k,v in query.items()): raise ValueError("Invalid query")
    if any(len(k)>1000 or isinstance(v,str) and len(v)>8192 for k,v in query.items()):
        raise ValueError("Invalid query")
    try:result=urlunsplit(("","",p.path,urlencode(query),""))
    except (UnicodeError,ValueError):raise ValueError("Invalid query") from None
    if len(result)>8192: raise ValueError("Redirect exceeds budget")
    return result

def redirect_named_query(request,name,*,parameters=None,query=None,status=303):
    path=redirect_named_path(request,name,parameters=parameters)
    return RedirectResponse(redirect_query(path,{} if query is None else query),status_code=redirect_status(status),headers={"Cache-Control":"no-store"})

def redirect_named_authorized(request,name,*,actor,authorize,parameters=None,status=303):
    from .orm_tools import sync_call
    params=redirect_parameters(parameters)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,dict(params)) is not True: raise PermissionError("Redirect denied")
    return RedirectResponse(redirect_named_path(request,name,parameters=params),status_code=redirect_status(status),headers={"Cache-Control":"no-store"})

def redirect_after_write(request,name,*,parameters=None):
    return redirect_named_query(request,name,parameters=parameters,status=303)

def redirect_preserve_method(request,name,*,parameters=None,permanent=False):
    if type(permanent) is not bool: raise ValueError("Invalid policy")
    return redirect_named_query(request,name,parameters=parameters,status=308 if permanent else 307)

def redirect_fragment(path,fragment):
    from urllib.parse import quote
    path=redirect_local_path(path)
    if "#" in path or not isinstance(fragment,str) or len(fragment)>1000: raise ValueError("Invalid fragment")
    try:result=path+"#"+quote(fragment,safe="")
    except UnicodeError:raise ValueError("Invalid fragment") from None
    if len(result)>8192:raise ValueError("Redirect exceeds budget")
    return result
