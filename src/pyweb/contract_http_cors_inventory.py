from urllib.parse import urlsplit
def normalize_origin(origin):
    if not isinstance(origin,str) or len(origin)>2048 or any(ord(c)<=32 or ord(c)==127 for c in origin):
        raise ValueError("Invalid origin")
    p=urlsplit(origin)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path or p.query or p.fragment or "?" in origin or "#" in origin or "\\" in origin:
        raise ValueError("Invalid origin")
    host=p.hostname.lower()
    if not host.isascii():
        raise ValueError("Expected ASCII host")
    host="["+host+"]" if ":" in host else host
    port=p.port
    default=80 if p.scheme=="http" else 443
    return p.scheme+"://"+host+(":"+str(port) if port is not None and port!=default else "")
def allowed_origins(origins):
    return tuple(dict.fromkeys(normalize_origin(o) for o in origins))
def origin_allowed(origin,origins):
    return normalize_origin(origin) in allowed_origins(origins)
def missing_origins(required,actual):
    current=set(allowed_origins(actual))
    return tuple(o for o in allowed_origins(required) if o not in current)
def common_origins(left,right):
    current=set(allowed_origins(right))
    return tuple(o for o in allowed_origins(left) if o in current)
