from fastapi import Response

def no_store(response:Response):
    response.headers["Cache-Control"]="private, no-store"
    response.headers["Pragma"]="no-cache"

def no_store_headers():
    return {"Cache-Control":"private, no-store","Pragma":"no-cache"}

def apply_no_store(response):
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
    return strip_cache_validators(apply_no_store(response))

def no_store_json(content,*,status_code=200):
    from fastapi.responses import JSONResponse
    return private_response(JSONResponse(content,status_code=status_code))

def no_store_redirect(url,*,status_code=303):
    from fastapi.responses import RedirectResponse
    if status_code not in (301,302,303,307,308):raise ValueError("Invalid redirect")
    return private_response(RedirectResponse(url,status_code=status_code))

def rewrite_headers(headers):
    remove={b"cache-control",b"pragma",b"expires",b"etag",b"last-modified",b"age"}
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

