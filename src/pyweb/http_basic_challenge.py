def basic_challenge(realm: str, *, utf8=True):
    if type(utf8) is not bool:raise ValueError('Invalid charset flag')
    if not isinstance(realm,str) or not realm or len(realm)>256 or any(ord(c)<32 or ord(c)>126 for c in realm):
        raise ValueError("Invalid realm")
    escaped=realm.replace("\\","\\\\").replace('"','\\"')
    return 'Basic realm="'+escaped+'"'+(', charset="UTF-8"' if utf8 else '')


def basic_unauthorized(realm,*,utf8=True):
    from starlette.responses import Response
    return Response(status_code=401,headers={"WWW-Authenticate":basic_challenge(realm,utf8=utf8),"Cache-Control":"no-store"})

def parse_basic(value):
    import base64,binascii,re
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid Basic credentials")
    match=re.fullmatch(r"(?i:Basic) +([A-Za-z0-9+/]+={0,2})",value)
    if not match:
        raise ValueError("Invalid Basic credentials")
    try:
        decoded=base64.b64decode(match.group(1),validate=True).decode("utf-8")
    except (binascii.Error,UnicodeError):
        raise ValueError("Invalid Basic credentials") from None
    username,sep,password=decoded.partition(":")
    if not sep or not username or any(ord(c)<32 or ord(c)==127 for c in decoded):
        raise ValueError("Invalid Basic credentials")
    return username,password

def basic_credentials_header(username,password):
    import base64
    if not isinstance(username,str) or not isinstance(password,str) or not username or ":" in username or any(ord(c)<32 or ord(c)==127 for c in username+password):
        raise ValueError("Invalid Basic credentials")
    encoded=base64.b64encode((username+":"+password).encode("utf-8")).decode("ascii")
    value="Basic "+encoded
    parse_basic(value)
    return value

def basic_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)):
        raise ValueError("Expected header inventory")
    values=tuple(islice(values,2))
    if len(values)>1:
        raise ValueError("Ambiguous authorization")
    return parse_basic(values[0]) if values else None

def basic_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000:
        raise ValueError("Header budget exceeded")
    try:
        return basic_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"authorization")
    except UnicodeError:
        raise ValueError("Invalid authorization") from None

def basic_matches(value,username,password):
    import hmac
    expected=parse_basic(basic_credentials_header(username,password))
    actual=parse_basic(value)
    left=hmac.compare_digest(actual[0].encode(),expected[0].encode())
    right=hmac.compare_digest(actual[1].encode(),expected[1].encode())
    return left and right

def basic_authorized(value,verify):
    from .orm_tools import sync_call
    if not callable(verify):
        raise TypeError("Expected credential verifier")
    try:
        username,password=parse_basic(value)
    except ValueError:
        return False
    result=sync_call(verify,username,password)
    if type(result) is not bool:
        raise TypeError("Expected boolean verification")
    return result

def basic_authenticate(value,verify,*,realm):
    basic_challenge(realm)
    if not basic_authorized(value,verify):
        from fastapi import HTTPException
        raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":basic_challenge(realm),"Cache-Control":"no-store"})
    return parse_basic(value)[0]

def basic_dependency(verify,*,realm):
    from fastapi import Request
    basic_challenge(realm)
    def dependency(request:Request):
        from fastapi import HTTPException
        values=request.headers.getlist("authorization")
        if len(values)!=1:
            raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":basic_challenge(realm),"Cache-Control":"no-store"})
        return basic_authenticate(values[0],verify,realm=realm)
    return dependency

def basic_challenge_headers(realm,*,utf8=True):
    return {"WWW-Authenticate":basic_challenge(realm,utf8=utf8),"Cache-Control":"no-store"}

def basic_forbidden():
    from starlette.responses import Response
    return Response(status_code=403,headers={"Cache-Control":"no-store"})
