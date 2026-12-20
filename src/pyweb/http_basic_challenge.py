def basic_challenge(realm: str, *, utf8=True):
    if type(utf8) is not bool:raise ValueError('Invalid charset flag')
    if not isinstance(realm,str) or not realm or len(realm)>256 or any(ord(c)<32 or ord(c)>126 for c in realm):
        raise ValueError("Invalid realm")
    escaped=realm.replace("\\","\\\\").replace('"','\\"')
    return 'Basic realm="'+escaped+'"'+(', charset="UTF-8"' if utf8 else '')


def basic_unauthorized(realm,*,utf8=True):
    from starlette.responses import Response
    return Response(status_code=401,headers={"WWW-Authenticate":basic_challenge(realm,utf8=utf8),"Cache-Control":"no-store"})
