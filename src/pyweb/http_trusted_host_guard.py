from starlette.middleware.trustedhost import TrustedHostMiddleware

def install_host_guard(app,hosts):
    if isinstance(hosts,str): raise TypeError("Expected host collection")
    hosts=tuple(dict.fromkeys(hosts))
    if not hosts or len(hosts)>100 or any(not isinstance(h,str) or not h or h=="*" or "/" in h or ":" in h or any(c.isspace() for c in h) for h in hosts):
        raise ValueError("Invalid allowed hosts")
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=list(hosts),www_redirect=False)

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
    if isinstance(hosts,str):raise ValueError("Expected host collection")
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

