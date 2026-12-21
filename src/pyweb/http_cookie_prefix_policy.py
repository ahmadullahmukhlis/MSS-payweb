def validate_cookie_prefix(name, *, secure=False, path=None, domain=None):
    if not isinstance(name,str) or not name or any(ord(c)<33 or ord(c)>126 or c in '()<>@,;:"/[]?={}\\' for c in name):
        raise ValueError("Invalid cookie name")
    if type(secure) is not bool:raise ValueError("Invalid Secure flag")
    prefix=name.lower()
    if prefix.startswith("__secure-") and not secure:
        raise ValueError("Secure flag required")
    if prefix.startswith("__host-") and (not secure or path!="/" or domain is not None):
        raise ValueError("Host cookie requires Secure, root path and no Domain")
    return name

def cookie_samesite(value):
    if not isinstance(value,str) or value.lower() not in ("strict","lax","none"): raise ValueError("Invalid SameSite")
    return value.lower()

def cookie_path(value):
    if not isinstance(value,str) or not value.startswith("/") or len(value)>1024 or any(ord(c)<32 or ord(c)>126 or c==";" for c in value): raise ValueError("Invalid cookie path")
    return value

def cookie_domain(value):
    import re
    if value is None: return None
    if not isinstance(value,str) or len(value)>253 or any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",label) for label in value.split(".")): raise ValueError("Invalid cookie domain")
    return value.lower()

def cookie_attributes(name,*,secure=True,httponly=True,path="/",domain=None,samesite="lax"):
    if type(httponly) is not bool: raise ValueError("Invalid HttpOnly")
    domain=cookie_domain(domain)
    path=cookie_path(path)
    samesite=cookie_samesite(samesite)
    validate_cookie_prefix(name,secure=secure,path=path,domain=domain)
    if samesite=="none" and not secure: raise ValueError("SameSite=None requires Secure")
    return {"secure":secure,"httponly":httponly,"path":path,"domain":domain,"samesite":samesite}

def cookie_value(value):
    if not isinstance(value,str) or len(value)>4096 or any(not (ord(c)==0x21 or 0x23<=ord(c)<=0x2b or 0x2d<=ord(c)<=0x3a or 0x3c<=ord(c)<=0x5b or 0x5d<=ord(c)<=0x7e) for c in value): raise ValueError("Invalid cookie value")
    return value

def cookie_max_age(value):
    if value is not None and (type(value) is not int or not 0<=value<=34560000): raise ValueError("Invalid cookie lifetime")
    return value

def secure_set_cookie(response,name,value,*,max_age=None,**policy):
    attributes=cookie_attributes(name,**policy)
    response.set_cookie(name,cookie_value(value),max_age=cookie_max_age(max_age),**attributes)
    return response

def secure_delete_cookie(response,name,**policy):
    attributes=cookie_attributes(name,**policy)
    response.delete_cookie(name,**attributes)
    return response

def host_cookie_name(name):
    if not isinstance(name,str) or name.lower().startswith(("__host-","__secure-")): raise ValueError("Expected unprefixed name")
    return validate_cookie_prefix("__Host-"+name,secure=True,path="/")

def secure_cookie_name(name):
    if not isinstance(name,str) or name.lower().startswith(("__host-","__secure-")): raise ValueError("Expected unprefixed name")
    return validate_cookie_prefix("__Secure-"+name,secure=True)

def auth_cookie_attributes(name,*,samesite='lax'):
    name=validate_cookie_prefix(name,secure=True,path='/',domain=None)
    if not name.lower().startswith('__host-') or len(name)<=7: raise ValueError('Host-prefixed name required')
    return cookie_attributes(name,secure=True,httponly=True,path='/',domain=None,samesite=samesite)

def auth_cookie_set(response,name,value,*,max_age=None,samesite='lax'):
    return secure_set_cookie(response,name,value,max_age=max_age,**auth_cookie_attributes(name,samesite=samesite))

def auth_cookie_delete(response,name,*,samesite='lax'):
    return secure_delete_cookie(response,name,**auth_cookie_attributes(name,samesite=samesite))

def cookie_request_pairs(header,*,maximum=100):
    if not isinstance(header,str) or len(header)>16384 or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid cookie header')
    result={}
    for part in header.split(';'):
        if not part.strip(): continue
        name,sep,value=part.strip().partition('=')
        if not sep or name in result or len(result)>=maximum: raise ValueError('Invalid or duplicate cookie')
        validate_cookie_prefix(name,secure=True,path='/');result[name]=cookie_value(value)
    return result

def cookie_request_value(header,name):
    validate_cookie_prefix(name,secure=True,path='/')
    return cookie_request_pairs(header).get(name)

def cookie_header_inventory(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected headers')
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid headers')
    return cookie_request_pairs('; '.join(rows))

def cookie_require_value(values,name):
    validate_cookie_prefix(name,secure=True,path='/');value=cookie_header_inventory(values).get(name)
    if not value: raise PermissionError('Cookie unavailable')
    return value

def cookie_match(values,name,expected):
    import hmac
    cookie_value(expected);value=cookie_header_inventory(values).get(name)
    return value is not None and hmac.compare_digest(value,expected)

def cookie_names(values):
    return tuple(cookie_header_inventory(values))

def auth_cookie_dependency(name):
    from fastapi import Request,HTTPException
    auth_cookie_attributes(name)
    def dependency(request:Request):
        try: return cookie_require_value(request.headers.getlist('cookie'),name)
        except (ValueError,PermissionError): raise HTTPException(401,'Authentication required',headers={'Cache-Control':'no-store'}) from None
    return dependency
