from urllib.parse import urlsplit
import ipaddress

def normalize_origin(value):
    if not isinstance(value,str) or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid origin")
    p=urlsplit(value)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment:
        raise ValueError("Invalid origin")
    host=p.hostname
    if ":" in host:
        host="["+str(ipaddress.IPv6Address(host))+"]"
    else:
        host=host.encode("idna").decode("ascii").lower()
        if any(not x or len(x)>63 or not x[0].isalnum() or not x[-1].isalnum() or any(not (c.isalnum() or c=="-") for c in x) for x in host.split(".")):
            raise ValueError("Invalid hostname")
    port=p.port
    default=443 if p.scheme=="https" else 80
    return f"{p.scheme}://{host}"+(f":{port}" if port is not None and port!=default else "")

def origin_inventory(values,*,maximum=100):
    from itertools import islice
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid origin inventory")
    values=tuple(islice(values,maximum+1))
    if len(values)>maximum: raise ValueError("Too many origins")
    result=[]
    for value in values:
        if not isinstance(value,str) or len(value)>2048 or "\\" in value or "%" in value: raise ValueError("Invalid origin")
        canonical=normalize_origin(value)
        if urlsplit(canonical).port==0: raise ValueError("Invalid port")
        result.append(canonical)
    return tuple(dict.fromkeys(result))

def origin_equals(left,right):
    return origin_inventory([left])==origin_inventory([right])

def origin_is_allowed(value,allowed):
    inventory=origin_inventory(allowed)
    try: return origin_inventory([value])[0] in inventory
    except (ValueError,UnicodeError): return False

def require_origin(value,allowed):
    if not origin_is_allowed(value,allowed): raise PermissionError("Origin not allowed")
    return origin_inventory([value])[0]

def origin_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous Origin")
    return origin_inventory(rows)[0] if rows else None

def origin_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return origin_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"origin")

def origin_intersection(left,right):
    allowed=set(origin_inventory(right))
    return tuple(v for v in origin_inventory(left) if v in allowed)

def origin_difference(left,right):
    allowed=set(origin_inventory(right))
    return tuple(v for v in origin_inventory(left) if v not in allowed)

def cors_origin_headers(value,allowed,*,credentials=False):
    if type(credentials) is not bool: raise ValueError("Invalid credentials flag")
    origin=require_origin(value,allowed)
    return {"Access-Control-Allow-Origin":origin,"Vary":"Origin",**({"Access-Control-Allow-Credentials":"true"} if credentials else {})}

def apply_cors_origin(response,value,allowed,*,credentials=False):
    from .header_vary import merge_vary
    headers=cors_origin_headers(value,allowed,credentials=credentials)
    headers["Vary"]=merge_vary(response.headers.get("Vary",""),"Origin")
    for key,val in headers.items(): response.headers[key]=val
    if not credentials and "Access-Control-Allow-Credentials" in response.headers: del response.headers["Access-Control-Allow-Credentials"]
    return response
