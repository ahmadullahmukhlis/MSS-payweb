import re

def parse_bearer(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid authorization header")
    match=re.fullmatch(r"(?i:Bearer) +([A-Za-z0-9._~+/\-]+=*)",value)
    if match is None: raise ValueError("Invalid bearer credentials")
    return match.group(1)

def bearer_header(token):
    if not isinstance(token,str): raise ValueError("Invalid token")
    header="Bearer "+token
    parse_bearer(header)
    return header

def bearer_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected header inventory")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous authorization")
    return parse_bearer(rows[0]) if rows else None

def bearer_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    try: return bearer_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"authorization")
    except UnicodeError: raise ValueError("Invalid authorization") from None

def bearer_matches(value,expected):
    import hmac
    token=parse_bearer(value)
    parse_bearer(bearer_header(expected))
    return hmac.compare_digest(token,expected)

def bearer_challenge(realm):
    if not isinstance(realm,str) or not 1<=len(realm)<=128 or not re.fullmatch(r"[A-Za-z0-9 ._-]+",realm): raise ValueError("Invalid realm")
    return 'Bearer realm="'+realm+'"'

def bearer_challenge_headers(realm):
    return {"WWW-Authenticate":bearer_challenge(realm),"Cache-Control":"no-store"}

def bearer_identity(value,resolve):
    from .orm_tools import sync_call
    if not callable(resolve): raise TypeError("Expected token resolver")
    try: token=parse_bearer(value)
    except ValueError: return None
    return sync_call(resolve,token)

def bearer_authenticate(value,resolve,*,realm):
    from fastapi import HTTPException
    headers=bearer_challenge_headers(realm)
    identity=bearer_identity(value,resolve)
    if identity is None: raise HTTPException(401,"Authentication required",headers=headers)
    return identity

def bearer_dependency(resolve,*,realm):
    from fastapi import Request,HTTPException
    if not callable(resolve): raise TypeError("Expected resolver")
    headers=bearer_challenge_headers(realm)
    def dependency(request:Request):
        values=request.headers.getlist("Authorization")
        if len(values)!=1: raise HTTPException(401,"Authentication required",headers=headers)
        return bearer_authenticate(values[0],resolve,realm=realm)
    return dependency

def bearer_unauthorized(realm):
    from starlette.responses import Response
    return Response(status_code=401,headers=bearer_challenge_headers(realm))

def bearer_parse_optional(value):
    try: return parse_bearer(value)
    except ValueError: return None

def bearer_require_single_header(values,*,realm):
    from fastapi import HTTPException
    headers=bearer_challenge_headers(realm)
    try: token=bearer_from_headers(values)
    except ValueError: token=None
    if token is None: raise HTTPException(401,'Authentication required',headers=headers)
    return token

async def async_bearer_identity(value,resolve):
    from inspect import isawaitable
    if not callable(resolve): raise TypeError('Expected resolver')
    token=bearer_parse_optional(value)
    if token is None: return None
    result=resolve(token)
    return await result if isawaitable(result) else result

async def async_bearer_authenticate(value,resolve,*,realm):
    from fastapi import HTTPException
    headers=bearer_challenge_headers(realm)
    identity=await async_bearer_identity(value,resolve)
    if identity is None: raise HTTPException(401,'Authentication required',headers=headers)
    return identity

def bearer_authenticate_headers(values,resolve,*,realm):
    token=bearer_require_single_header(values,realm=realm)
    return bearer_authenticate(bearer_header(token),resolve,realm=realm)

async def async_bearer_authenticate_headers(values,resolve,*,realm):
    token=bearer_require_single_header(values,realm=realm)
    return await async_bearer_authenticate(bearer_header(token),resolve,realm=realm)

def async_bearer_dependency(resolve,*,realm):
    from fastapi import Request
    if not callable(resolve): raise TypeError('Expected resolver')
    bearer_challenge(realm)
    async def dependency(request:Request):
        return await async_bearer_authenticate_headers(request.headers.getlist('authorization'),resolve,realm=realm)
    return dependency

def bearer_require_permission(identity,authorize):
    from .orm_tools import sync_call
    from fastapi import HTTPException
    if not callable(authorize): raise TypeError('Expected authorization callback')
    if sync_call(authorize,identity) is not True: raise HTTPException(403,'Access denied',headers={'Cache-Control':'no-store'})
    return identity

async def async_bearer_require_permission(identity,authorize):
    from inspect import isawaitable
    from fastapi import HTTPException
    if not callable(authorize): raise TypeError('Expected authorization callback')
    result=authorize(identity)
    if isawaitable(result): result=await result
    if result is not True: raise HTTPException(403,'Access denied',headers={'Cache-Control':'no-store'})
    return identity

def async_bearer_authorized_dependency(resolve,authorize,*,realm):
    from fastapi import Request
    base=async_bearer_dependency(resolve,realm=realm)
    if not callable(authorize): raise TypeError('Expected authorization callback')
    async def dependency(request:Request):
        return await async_bearer_require_permission(await base(request),authorize)
    return dependency


def bearer_authorized_dependency(resolve, authorize, *, realm):
    """Authenticate exactly one Authorization header, then authorize identity."""
    from fastapi import Request
    base = bearer_dependency(resolve, realm=realm)
    if not callable(authorize):
        raise TypeError("Expected authorization callback")
    def dependency(request: Request):
        return bearer_require_permission(base(request), authorize)
    return dependency
