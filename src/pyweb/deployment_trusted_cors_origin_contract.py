from urllib.parse import urlsplit
import ipaddress
def validate_origins(origins,*,allow_localhost=False):
    if isinstance(origins,str):raise TypeError("Expected origin collection")
    result=[]
    for origin in origins:
        if not isinstance(origin,str) or not origin or any(c.isspace() or ord(c)<32 for c in origin) or "\\" in origin:raise ValueError("Invalid origin")
        parsed=urlsplit(origin)
        host=parsed.hostname
        if not host or parsed.username is not None or parsed.password is not None or parsed.path or parsed.query or parsed.fragment or "*" in origin:raise ValueError("Explicit origin required")
        local=host=="localhost"
        try:local=local or ipaddress.ip_address(host).is_loopback
        except ValueError:pass
        if parsed.scheme!="https" and not (allow_localhost and local and parsed.scheme=="http"):raise ValueError("HTTPS origin required")
        port=parsed.port
        default=443 if parsed.scheme=="https" else 80
        authority="["+host+"]" if ":" in host else host
        canonical=parsed.scheme+"://"+authority+(":"+str(port) if port and port!=default else "")
        if canonical!=origin:raise ValueError("Canonical origin required")
        if canonical not in result:result.append(canonical)
    return tuple(result)
