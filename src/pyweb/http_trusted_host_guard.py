import re
from itertools import islice
from starlette.middleware.trustedhost import TrustedHostMiddleware
_LABEL=re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
def install_host_guard(app,hosts):
    if isinstance(hosts,(str,bytes)):raise TypeError("Expected host collection")
    raw=tuple(islice(hosts,101))
    if not 1<=len(raw)<=100:raise ValueError("Invalid allowed hosts")
    names=[]
    for host in raw:
        if not isinstance(host,str) or not host.isascii() or not 1<=len(host)<=253:raise ValueError("Invalid allowed host")
        host=host.lower()
        domain=host[2:] if host.startswith("*.") else host
        if not all(_LABEL.fullmatch(label) for label in domain.split(".")):raise ValueError("Invalid allowed host")
        names.append(host)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=list(dict.fromkeys(names)),www_redirect=False)

def normalize_hostname(host):
    import re
    if not isinstance(host,str) or not host.isascii() or not 1<=len(host)<=253 or host.endswith("."):raise ValueError("Invalid hostname")
    host=host.lower()
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in host.split(".")):raise ValueError("Invalid hostname")
    return host

def normalize_pattern(pattern):
    if isinstance(pattern,str) and pattern.startswith("*."):
        host=normalize_hostname(pattern[2:])
        if "." not in host:raise ValueError("Wildcard must have multiple labels")
        return "*."+host
    return normalize_hostname(pattern)

def normalize_hosts(hosts):
    from itertools import islice
    if isinstance(hosts,(str,bytes)):raise ValueError("Expected host collection")
    values=tuple(islice(hosts,101))
    if not 1<=len(values)<=100:raise ValueError("Invalid host selection")
    return tuple(dict.fromkeys(normalize_pattern(h) for h in values))

def host_matches(host,pattern):
    host=normalize_hostname(host);pattern=normalize_pattern(pattern)
    return host.endswith(pattern[1:]) and host!=pattern[2:] if pattern.startswith("*.") else host==pattern

def host_allowed(host,hosts):
    host=normalize_hostname(host)
    return any(host_matches(host,p) for p in normalize_hosts(hosts))

def require_host(host,hosts):
    if not host_allowed(host,hosts):raise PermissionError("Host not allowed")
    return normalize_hostname(host)

def host_report(host,hosts):
    patterns=normalize_hosts(hosts);host=normalize_hostname(host)
    matched=tuple(p for p in patterns if host_matches(host,p))
    return {"host":host,"allowed":bool(matched),"matches":matched}

def host_changes(previous,current):
    a=set(normalize_hosts(previous));b=set(normalize_hosts(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def install_strict_host_guard(app,hosts):
    # Restrict to normalized DNS names; Starlette handles the actual Host header.
    patterns=normalize_hosts(hosts)
    install_host_guard(app,patterns)
    return patterns

def host_policy_report(hosts):
    patterns=normalize_hosts(hosts)
    return {"exact":tuple(p for p in patterns if not p.startswith("*.")),"wildcards":tuple(p for p in patterns if p.startswith("*.")),"count":len(patterns)}

def parse_host_authority(value):
    if not isinstance(value,str) or not value or len(value)>260 or value.count(":")>1:
        raise ValueError("Invalid DNS authority")
    hostname,separator,port=value.partition(":")
    hostname=normalize_hostname(hostname)
    if not separator:return hostname,None
    if not port.isascii() or not port.isdigit() or len(port)>5 or not 1<=int(port)<=65535:
        raise ValueError("Invalid port")
    return hostname,int(port)


def host_authority_header(headers):
    values=[]
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=2:
            raise ValueError("Invalid header")
        key,value=row
        if not isinstance(key,bytes) or not isinstance(value,bytes):raise ValueError("Invalid header")
        if key.lower()==b"host":
            try:values.append(value.decode("ascii"))
            except UnicodeError:raise ValueError("Invalid host authority") from None
    if len(values)!=1:raise ValueError("Expected one Host header")
    return parse_host_authority(values[0])


def host_port_inventory(ports):
    if isinstance(ports,(str,bytes)):raise ValueError("Expected port collection")
    rows=tuple(islice(ports,101))
    if not rows or len(rows)>100 or any(type(p) is not int or not 1<=p<=65535 for p in rows):
        raise ValueError("Invalid ports")
    return tuple(dict.fromkeys(rows))


def host_effective_port(port,scheme):
    if scheme not in ("http","https"):raise ValueError("Invalid scheme")
    if port is None:return 443 if scheme=="https" else 80
    if type(port) is not int or not 1<=port<=65535:raise ValueError("Invalid port")
    return port


def host_authority_allowed(authority,hosts,ports,*,scheme="https"):
    host,port=parse_host_authority(authority)
    return host_allowed(host,hosts) and host_effective_port(port,scheme) in host_port_inventory(ports)


def require_host_authority(authority,hosts,ports,*,scheme="https"):
    if not host_authority_allowed(authority,hosts,ports,scheme=scheme):
        raise PermissionError("Authority denied")
    return parse_host_authority(authority)


def host_authority_report(authority,hosts,ports,*,scheme="https"):
    host,port=parse_host_authority(authority)
    report=host_report(host,hosts);effective=host_effective_port(port,scheme)
    port_allowed=effective in host_port_inventory(ports)
    return {**report,"port":effective,"port_allowed":port_allowed,"allowed":report["allowed"] and port_allowed}


def host_scope_report(scope,hosts,ports):
    if scope.get("type") not in ("http","websocket"):raise ValueError("Unsupported scope")
    hostname,port=host_authority_header(scope.get("headers",()))
    scheme={"ws":"http","wss":"https"}.get(scope.get("scheme"),scope.get("scheme"))
    return host_authority_report(hostname if port is None else f"{hostname}:{port}",hosts,ports,scheme=scheme)


def require_host_scope(scope,hosts,ports):
    report=host_scope_report(scope,hosts,ports)
    if not report["allowed"]:raise PermissionError("Authority denied")
    return report


def host_authority_guard(app,hosts,ports):
    from starlette.responses import PlainTextResponse
    if not callable(app):raise TypeError("Expected application")
    hosts=normalize_hosts(hosts);ports=host_port_inventory(ports)
    async def guarded(scope,receive,send):
        if scope.get("type") not in ("http","websocket"):return await app(scope,receive,send)
        try:require_host_scope(scope,hosts,ports)
        except (ValueError,PermissionError):
            if scope["type"]=="websocket":return await send({"type":"websocket.close","code":1008})
            return await PlainTextResponse("Invalid host",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        return await app(scope,receive,send)
    return guarded


class StrictAuthorityGuard:
    """ASGI host and port admission, optionally including literal IP addresses."""
    def __init__(self, app, *, hosts, ports, ip_addresses=()):
        from ipaddress import ip_address
        if not callable(app):
            raise TypeError("Expected application")
        self.app=app
        if isinstance(hosts,(str,bytes)):raise ValueError("Invalid host inventory")
        rows=tuple(islice(hosts,101))
        if len(rows)>100:
            raise ValueError("Invalid hosts")
        self.hosts=normalize_hosts(rows) if rows else ()
        if isinstance(ip_addresses,(str,bytes)):
            raise ValueError("Invalid IP inventory")
        addresses=tuple(islice(ip_addresses,101))
        if len(addresses)>100 or any(not isinstance(v,str) or "%" in v for v in addresses):
            raise ValueError("Invalid IP inventory")
        self.addresses=frozenset(ip_address(v) for v in addresses)
        if not self.hosts and not self.addresses:
            raise ValueError("Expected allowed authorities")
        self.ports=host_port_inventory(ports)

    @staticmethod
    def authority(value):
        from ipaddress import IPv6Address
        if not isinstance(value,str) or not value.isascii() or len(value)>260:
            raise ValueError("Invalid authority")
        if not value.startswith("["):
            return parse_host_authority(value)
        address,separator,tail=value[1:].partition("]")
        if not separator or "%" in address:
            raise ValueError("Invalid IPv6 authority")
        host=str(IPv6Address(address))
        if not tail:
            return host,None
        if not tail.startswith(":"):
            raise ValueError("Invalid IPv6 authority")
        _,port=parse_host_authority("host"+tail)
        return host,port

    def admits(self, scope):
        from ipaddress import ip_address
        rows=tuple(islice(scope.get("headers",()),1001))
        if len(rows)>1000:
            raise ValueError("Header budget exceeded")
        values=[]
        for row in rows:
            if not isinstance(row,(list,tuple)) or len(row)!=2:
                raise ValueError("Invalid header")
            key,value=row
            if not isinstance(key,bytes) or not isinstance(value,bytes):
                raise ValueError("Invalid header")
            if key.lower()==b"host":
                values.append(value.decode("ascii"))
        if len(values)!=1:
            raise ValueError("Expected one Host header")
        host,port=self.authority(values[0])
        scheme={"ws":"http","wss":"https"}.get(scope.get("scheme"),scope.get("scheme"))
        if host_effective_port(port,scheme) not in self.ports:
            return False
        try: address=ip_address(host)
        except ValueError:
            return any(host_matches(host,pattern) for pattern in self.hosts)
        return address in self.addresses

    async def __call__(self,scope,receive,send):
        from starlette.responses import PlainTextResponse
        if scope.get("type") not in ("http","websocket"):
            return await self.app(scope,receive,send)
        try: allowed=self.admits(scope)
        except (ValueError,TypeError): allowed=False
        if not allowed:
            if scope["type"]=="websocket":
                return await send({"type":"websocket.close","code":1008})
            return await PlainTextResponse("Invalid host",status_code=400,
                headers={"Cache-Control":"no-store"})(scope,receive,send)
        return await self.app(scope,receive,send)


def install_authority_guard(app, **options):
    app.add_middleware(StrictAuthorityGuard, **options)
    return app
