from urllib.parse import urlsplit
def credentialed_origins(origins):
    result=[]
    for value in origins:
        if not isinstance(value,str) or any(c.isspace() for c in value):raise ValueError("Invalid origin")
        p=urlsplit(value)
        if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None or p.path or p.query or p.fragment or "*" in value:raise ValueError("Explicit origin required")
        if p.scheme=="http" and p.hostname not in ("localhost","127.0.0.1","::1"):raise ValueError("HTTPS required")
        _=p.port
        if value not in result:result.append(value)
    if not result:raise ValueError("Origin allowlist required")
    return result
