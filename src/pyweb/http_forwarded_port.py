from urllib.parse import urlsplit

def origin_port(origin):
    if not isinstance(origin,str) or len(origin)>2048 or '\\' in origin or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in origin): raise ValueError("Invalid origin")
    p=urlsplit(origin)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment: raise ValueError("Invalid origin")
    port=p.port
    if port==0 or p.netloc.endswith(':'): raise ValueError("Invalid port")
    return port if port is not None else (443 if p.scheme=="https" else 80)
