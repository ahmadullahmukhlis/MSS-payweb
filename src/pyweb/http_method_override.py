from collections.abc import Mapping

def resolve_method(method: str, headers: Mapping[str,str], *, enabled=False):
    """Resolve a trusted application's POST override; authorization must use the result."""
    if not isinstance(method,str) or method not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"):
        raise ValueError("Invalid method")
    if not enabled or method!="POST":
        return method
    values=[value for key,value in headers.items() if key.lower()=="x-http-method-override"]
    if not values:
        return method
    if len(values)!=1 or values[0] not in ("PUT","PATCH","DELETE"):
        raise ValueError("Invalid method override")
    return values[0]

def override_header_values(headers):
    if not isinstance(headers,(list,tuple)) or len(headers)>1000: raise ValueError("Invalid headers")
    return tuple(v for k,v in headers if isinstance(k,bytes) and k.lower()==b"x-http-method-override")

def override_allowed_methods(methods):
    if not isinstance(methods,(tuple,list)) or not methods or len(set(methods))!=len(methods) or any(m not in ("PUT","PATCH","DELETE") for m in methods): raise ValueError("Invalid methods")
    return frozenset(methods)

def override_resolve_scope(scope,*,enabled=False,allowed=('PUT','PATCH','DELETE')):
    if type(enabled) is not bool: raise ValueError("Invalid policy")
    methods=override_allowed_methods(allowed)
    if scope.get("type")!="http" or not enabled or scope.get("method")!="POST": return scope
    values=override_header_values(scope.get("headers",[]))
    if not values: return scope
    if len(values)!=1 or not isinstance(values[0],bytes): raise ValueError("Invalid override")
    try: method=values[0].decode("ascii")
    except UnicodeDecodeError: raise ValueError("Invalid override") from None
    if method not in methods: raise ValueError("Method denied")
    headers=[(k,v) for k,v in scope.get("headers",[]) if k.lower()!=b"x-http-method-override"]
    return {**scope,"method":method,"headers":headers}

def override_requested(scope):
    return bool(override_header_values(scope.get("headers",[]))) if scope.get("type")=="http" else False

def override_effective_method(scope,**policy):
    return override_resolve_scope(scope,**policy).get("method")

def override_strip(scope):
    if scope.get("type")!="http": return scope
    return {**scope,"headers":[(k,v) for k,v in scope.get("headers",[]) if k.lower()!=b"x-http-method-override"]}

def override_authorized_scope(scope,authorize,**policy):
    from .orm_tools import sync_call
    if not callable(authorize): raise TypeError("Expected authorization")
    resolved=override_resolve_scope(scope,**policy)
    if resolved.get("method")!=scope.get("method") and sync_call(authorize,scope,resolved["method"]) is not True: raise PermissionError("Override denied")
    return override_strip(resolved)

def override_policy_report(scope,**policy):
    method=scope.get("method");effective=override_effective_method(scope,**policy)
    return {"original":method,"effective":effective,"changed":method!=effective,"requested":override_requested(scope)}

def override_middleware(app,authorize,*,enabled=False,allowed=('PUT','PATCH','DELETE')):
    if not callable(app) or not callable(authorize) or type(enabled) is not bool: raise TypeError("Invalid middleware")
    allowed=tuple(override_allowed_methods(allowed))
    async def middleware(scope,receive,send):
        try: scope=override_authorized_scope(scope,authorize,enabled=enabled,allowed=allowed)
        except (PermissionError,ValueError) as exc:
            status=403 if isinstance(exc,PermissionError) else 400
            await send({"type":"http.response.start","status":status,"headers":[(b"content-length",b"0")]})
            await send({"type":"http.response.body","body":b""});return
        await app(scope,receive,send)
    return middleware

def override_reject_scope(scope):
    if override_requested(scope): raise ValueError("Method override is not accepted")
    return scope


def override_async_middleware(app,authorize,*,enabled=False,allowed=("PUT","PATCH","DELETE")):
    """Resolve the effective method before routing, after explicit authorization."""
    from inspect import isawaitable,iscoroutinefunction
    from starlette.concurrency import run_in_threadpool
    if not callable(app) or not callable(authorize) or type(enabled) is not bool:
        raise TypeError("Invalid middleware")
    allowed=tuple(override_allowed_methods(allowed))
    async def middleware(scope,receive,send):
        if scope.get("type")!="http":return await app(scope,receive,send)
        try:
            resolved=override_resolve_scope(scope,enabled=enabled,allowed=allowed)
            if resolved.get("method")!=scope.get("method"):
                if iscoroutinefunction(authorize):decision=await authorize(scope,resolved["method"])
                else:
                    decision=await run_in_threadpool(authorize,scope,resolved["method"])
                    if isawaitable(decision):decision=await decision
                if decision is not True:raise PermissionError("Override denied")
            resolved=override_strip(resolved)
        except (PermissionError,ValueError):
            import sys
            status=403 if isinstance(sys.exc_info()[1],PermissionError) else 400
            await send({"type":"http.response.start","status":status,"headers":[(b"content-length",b"0"),(b"cache-control",b"no-store")]})
            await send({"type":"http.response.body","body":b""})
            return
        return await app(resolved,receive,send)
    return middleware
