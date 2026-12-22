import re

def negotiate_version(value, supported, *, default):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError('Expected version inventory')
    versions=tuple(islice(supported,101))
    if len(versions)>100 or len(set(versions))!=len(versions):raise ValueError('Invalid version inventory')
    if not versions or any(not isinstance(v,str) or not re.fullmatch(r"v[1-9][0-9]{0,5}",v) for v in versions) or default not in versions:
        raise ValueError("Invalid supported versions")
    if value is None: return default
    if not isinstance(value,str) or value not in versions:
        raise ValueError("Unsupported API version")
    return value


def latest_version(supported):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError("Expected version inventory")
    versions=tuple(islice(supported,101))
    if not versions:raise ValueError("No supported versions")
    negotiate_version(None,versions,default=versions[0])
    return max(versions,key=lambda version:int(version[1:]))

def version_number(value):
    negotiate_version(value,[value],default=value)
    return int(value[1:])

def sorted_versions(supported):
    from itertools import islice
    if isinstance(supported,(str,bytes)): raise ValueError("Expected versions")
    values=tuple(islice(supported,101))
    if not values: raise ValueError("Missing versions")
    negotiate_version(None,values,default=values[0])
    return tuple(sorted(values,key=version_number))

def oldest_version(supported):
    return sorted_versions(supported)[0]

def next_version(value,supported):
    versions=sorted_versions(supported)
    index=versions.index(negotiate_version(value,versions,default=versions[0]))
    return versions[index+1] if index+1<len(versions) else None

def previous_version(value,supported):
    versions=sorted_versions(supported)
    index=versions.index(negotiate_version(value,versions,default=versions[0]))
    return versions[index-1] if index else None

def version_changes(before,after):
    a,b=sorted_versions(before),sorted_versions(after)
    return {"added":tuple(v for v in b if v not in a),"removed":tuple(v for v in a if v not in b)}

def version_from_headers(values,supported,*,default):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous version")
    return negotiate_version(rows[0] if rows else None,supported,default=default)

def version_report(value,supported,*,default,deprecated=()):
    versions=sorted_versions(supported)
    from itertools import islice
    if isinstance(deprecated,(str,bytes)): raise ValueError("Expected deprecated versions")
    retired=tuple(islice(deprecated,101))
    if len(retired)>100 or any(v not in versions for v in retired): raise ValueError("Invalid deprecation inventory")
    selected=negotiate_version(value,versions,default=default)
    return {"selected":selected,"latest":versions[-1],"deprecated":selected in retired}

def version_dependency(supported,*,default):
    from fastapi import Request,HTTPException
    versions=sorted_versions(supported)
    negotiate_version(None,versions,default=default)
    def dependency(request:Request):
        try: return version_from_headers(request.headers.getlist("X-API-Version"),versions,default=default)
        except ValueError: raise HTTPException(400,"Unsupported or ambiguous API version") from None
    return dependency

def apply_version_header(response,value,supported,*,default):
    selected=negotiate_version(value,supported,default=default)
    from .header_vary import merge_vary
    response.headers["X-API-Version"]=selected
    response.headers["Vary"]=merge_vary(response.headers.get("Vary",""),"X-API-Version")
    return response

def version_header_policy(supported,*,default,header="X-API-Version"):
    versions=sorted_versions(supported)
    negotiate_version(None,versions,default=default)
    if not isinstance(header,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,63}",header):raise ValueError("Invalid version header")
    return {"supported":versions,"default":default,"header":header}

def version_request_selection(request,policy):
    policy=version_header_policy(**policy)
    return version_from_headers(request.headers.getlist(policy["header"]),policy["supported"],default=policy["default"])

def version_handler_registry(handlers,policy):
    policy=version_header_policy(**policy)
    if not isinstance(handlers,dict) or handlers.keys()!=set(policy["supported"]) or any(not callable(v) for v in handlers.values()):raise ValueError("Handler inventory mismatch")
    return dict(handlers)

def version_authorized_selection(request,policy,*,actor,authorize):
    from .orm_tools import sync_call
    version=version_request_selection(request,policy)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,version) is not True:raise PermissionError("Version denied")
    return version

def version_dispatch(request,handlers,policy,*,actor,authorize):
    from .orm_tools import sync_call
    handlers=version_handler_registry(handlers,policy)
    version=version_authorized_selection(request,policy,actor=actor,authorize=authorize)
    return version,sync_call(handlers[version],request,actor)

def version_response(response,version,policy):
    from .header_vary import merge_vary
    policy=version_header_policy(**policy)
    selected=negotiate_version(version,policy["supported"],default=policy["default"])
    response.headers[policy["header"]]=selected
    response.headers["Vary"]=merge_vary(response.headers.get("Vary",""),policy["header"])
    return response

def version_json_response(result,version,policy):
    from fastapi.encoders import jsonable_encoder
    from starlette.responses import JSONResponse
    response=JSONResponse(jsonable_encoder(result),headers={"Cache-Control":"no-store"})
    return version_response(response,version,policy)

def version_dispatch_endpoint(handlers,policy,authorize,current_user):
    from fastapi import Request,Depends,HTTPException
    policy=version_header_policy(**policy);handlers=version_handler_registry(handlers,policy)
    if not callable(authorize) or not callable(current_user):raise TypeError("Expected policies")
    def endpoint(request:Request,user=Depends(current_user)):
        if user is None:raise HTTPException(401)
        try:version,result=version_dispatch(request,handlers,policy,actor=user,authorize=authorize)
        except PermissionError:raise HTTPException(403,"Version denied") from None
        except ValueError:raise HTTPException(400,"Invalid version") from None
        return version_json_response(result,version,policy)
    return endpoint

def version_dispatch_install(app,path,handlers,policy,authorize,current_user):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid route")
    if any(getattr(r,"path",None)==path and "GET" in (getattr(r,"methods",None) or ()) for r in app.routes):raise ValueError("Duplicate route")
    endpoint=version_dispatch_endpoint(handlers,policy,authorize,current_user)
    app.add_api_route(path,endpoint,methods=["GET"])
    return endpoint

def version_request_report(request,policy):
    policy=version_header_policy(**policy)
    return {"selected":version_request_selection(request,policy),"explicit":bool(request.headers.getlist(policy["header"])),"latest":latest_version(policy["supported"])}
