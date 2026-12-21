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
