"""Defense-in-depth response cache protection for credential-bearing requests.

Place outside response caching middleware. This cannot make an already cached
response safe or replace authorization.
"""
from itertools import islice
import re

def cache_credential_names(names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=32:
        raise ValueError("Invalid credential header policy")
    result=[]
    for name in names:
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_`|~-]{1,80}",name):
            raise ValueError("Invalid header name")
        result.append(name.lower().encode("ascii"))
    if len(set(result))!=len(result):raise ValueError("Duplicate header")
    return frozenset(result)

def cache_headers_inventory(headers,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid header budget")
    rows=tuple(islice(headers,maximum+1))
    if len(rows)>maximum or any(not isinstance(row,(list,tuple)) or len(row)!=2 or not all(isinstance(x,bytes) for x in row) for row in rows):
        raise ValueError("Invalid ASGI headers")
    return rows

def credential_request(scope,names=("authorization","cookie","proxy-authorization")):
    if scope.get("type")!="http":return False
    selected=cache_credential_names(names)
    try:rows=cache_headers_inventory(scope.get("headers",()))
    except ValueError:return True
    return any(k.lower() in selected for k,v in rows)

def sets_session_cookie(headers):
    return any(k.lower()==b"set-cookie" for k,v in cache_headers_inventory(headers))

def cache_private_reason(scope,headers,*,names=("authorization","cookie","proxy-authorization"),protect_cookie=True):
    if type(protect_cookie) is not bool:raise ValueError("Invalid cookie policy")
    if credential_request(scope,names):return "credential"
    if protect_cookie and sets_session_cookie(headers):return "set-cookie"
    return None

def cache_guard_headers(headers):
    rows=cache_headers_inventory(headers)
    remove={b"cache-control",b"age",b"expires",b"pragma",b"etag",b"last-modified",b"surrogate-control",b"cdn-cache-control",b"cloudflare-cdn-cache-control",b"x-accel-expires",b"edge-cache-tag",b"surrogate-key"}
    return [(k,v) for k,v in rows if k.lower() not in remove]+[(b"cache-control",b"private, no-store"),(b"pragma",b"no-cache")]

def cache_guard_message(scope,message,*,names=("authorization","cookie","proxy-authorization"),protect_cookie=True):
    if message.get("type")!="http.response.start":return message
    if cache_private_reason(scope,message.get("headers",()),names=names,protect_cookie=protect_cookie) is None:return message
    return {**message,"headers":cache_guard_headers(message.get("headers",()))}

def cache_guard_report(headers):
    rows=cache_headers_inventory(headers)
    cache=[v.lower().strip() for k,v in rows if k.lower()==b"cache-control"]
    forbidden={b"age",b"expires",b"etag",b"last-modified",b"surrogate-control",b"cdn-cache-control",b"cloudflare-cdn-cache-control",b"x-accel-expires",b"edge-cache-tag",b"surrogate-key"}
    present=tuple(sorted({k.lower().decode("ascii") for k,v in rows if k.lower() in forbidden}))
    return {"protected":cache==[b"private, no-store"] and not present,"conflicting_headers":present}

class AuthenticatedCacheGuard:
    def __init__(self,app,*,names=("authorization","cookie","proxy-authorization"),protect_cookie=True):
        if not callable(app) or type(protect_cookie) is not bool:raise ValueError("Invalid cache guard")
        cache_credential_names(names)
        self.app,self.names,self.protect_cookie=app,tuple(names),protect_cookie
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http":
            await self.app(scope,receive,send);return
        async def guarded(message):
            await send(cache_guard_message(scope,message,names=self.names,protect_cookie=self.protect_cookie))
        await self.app(scope,receive,guarded)

def install_authenticated_cache_guard(app,**policy):
    # Validate at installation, rather than on the first request.
    AuthenticatedCacheGuard(app,**policy)
    app.add_middleware(AuthenticatedCacheGuard,**policy)
    return app
