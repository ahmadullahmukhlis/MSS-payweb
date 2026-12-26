from fastapi import Response

def apply_no_store(response,*,clear_validators=True):
    if type(clear_validators) is not bool:raise ValueError("Invalid cache policy")
    response.headers["Cache-Control"]="private, no-store"
    response.headers["Pragma"]="no-cache"
    response.headers["Expires"]="Thu, 01 Jan 1970 00:00:00 GMT"
    for name in ("Age","Surrogate-Control","CDN-Cache-Control","Cloudflare-CDN-Cache-Control","X-Accel-Expires"):
        if name in response.headers:del response.headers[name]
    if clear_validators:
        for name in ("ETag","Last-Modified"):
            if name in response.headers:del response.headers[name]
    return response

def no_store(response:Response):
    apply_no_store(response)

def no_store_headers():
    return {"Cache-Control":"private, no-store","Pragma":"no-cache"}

def apply_no_store_without_expiry(response):
    no_store(response)
    response.headers.pop("expires",None) if hasattr(response.headers,"pop") else None
    if "expires" in response.headers:del response.headers["expires"]
    return response

def is_no_store(headers):
    return any(token.strip().lower()=="no-store" for token in headers.get("cache-control","").split(","))

def require_no_store(response):
    if not is_no_store(response.headers):raise ValueError("No-store policy missing")
    return response

def strip_cache_validators(response):
    for key in ("etag","last-modified","expires","age"):
        if key in response.headers:del response.headers[key]
    return response

def private_response(response):
    return strip_cache_validators(apply_no_store_without_expiry(response))

def no_store_json(content,*,status_code=200):
    from fastapi.responses import JSONResponse
    return private_response(JSONResponse(content,status_code=status_code))

def no_store_redirect(url,*,status_code=303):
    from fastapi.responses import RedirectResponse
    if status_code not in (301,302,303,307,308):raise ValueError("Invalid redirect")
    return private_response(RedirectResponse(url,status_code=status_code))

def rewrite_headers(headers):
    remove={b"cache-control",b"pragma",b"expires",b"etag",b"last-modified",b"age",b"surrogate-control",b"cdn-cache-control",b"cloudflare-cdn-cache-control",b"x-accel-expires"}
    return [(k,v) for k,v in headers if k.lower() not in remove]+[(k.lower().encode("ascii"),v.encode("ascii")) for k,v in no_store_headers().items()]

class NoStoreMiddleware:
    def __init__(self,app,*,predicate):
        if not callable(predicate):raise TypeError("Predicate required")
        self.app,self.predicate=app,predicate
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http" or self.predicate(scope) is not True:return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":message={**message,"headers":rewrite_headers(message.get("headers",[]))}
            await send(message)
        return await self.app(scope,receive,wrapped)

def no_store_audit(headers):
    from collections.abc import Mapping
    if not isinstance(headers,Mapping): raise TypeError("Expected headers")
    normalized={}
    for key,value in headers.items():
        normalized.setdefault(key.lower(),[]).append(value)
    directives={v.strip().lower() for line in normalized.get("cache-control",()) for v in line.split(",")}
    conflicting=tuple(k for k in ("age","etag","last-modified","surrogate-control","cdn-cache-control","cloudflare-cdn-cache-control","x-accel-expires") if k in normalized)
    return {"no_store":"no-store" in directives,"private":"private" in directives,"conflicting":conflicting,"public":"public" in directives}

def no_store_compliant(headers):
    report=no_store_audit(headers)
    return report["no_store"] and report["private"] and not report["public"] and not report["conflicting"]

def no_store_require_compliant(response):
    if not no_store_compliant(response.headers): raise ValueError("Private cache policy not enforced")
    return response

def no_store_status(response,*,statuses=(401,403,404,422,500)):
    from .http_status_classification import status_class
    if not isinstance(statuses,(list,tuple)) or len(statuses)>100: raise ValueError("Invalid statuses")
    for status in statuses: status_class(status)
    return apply_no_store(response) if response.status_code in statuses else response

def no_store_path_predicate(paths):
    if not isinstance(paths,(list,tuple)) or not 1<=len(paths)<=100 or any(not isinstance(p,str) or not p.startswith("/") or "?" in p or "#" in p or len(p)>1024 for p in paths): raise ValueError("Invalid paths")
    prefixes=tuple(p.rstrip("/") or "/" for p in paths)
    return lambda scope: any(p=="/" or scope.get("path")==p or scope.get("path","").startswith(p+"/") for p in prefixes)

def no_store_method_predicate(methods):
    from .http_methods import method_inventory,normalize_method
    values=method_inventory(methods)
    return lambda scope: normalize_method(scope.get("method","GET")) in values

def no_store_any(*predicates):
    if not 1<=len(predicates)<=32 or any(not callable(p) for p in predicates): raise ValueError("Invalid predicates")
    return lambda scope:any(p(scope) is True for p in predicates)

def no_store_all(*predicates):
    if not 1<=len(predicates)<=32 or any(not callable(p) for p in predicates): raise ValueError("Invalid predicates")
    return lambda scope:all(p(scope) is True for p in predicates)

def no_store_install(app,*,predicate):
    if not callable(predicate): raise TypeError("Expected predicate")
    app.add_middleware(NoStoreMiddleware,predicate=predicate)
    return app

def no_store_empty(*,status=204):
    if status not in (200,202,204,205): raise ValueError("Invalid empty response status")
    return private_response(Response(status_code=status))
