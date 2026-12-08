from starlette.middleware.trustedhost import TrustedHostMiddleware

def install_host_guard(app,hosts):
    if isinstance(hosts,str): raise TypeError("Expected host collection")
    hosts=tuple(dict.fromkeys(hosts))
    if not hosts or len(hosts)>100 or any(not isinstance(h,str) or not h or h=="*" or "/" in h or ":" in h or any(c.isspace() for c in h) for h in hosts):
        raise ValueError("Invalid allowed hosts")
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=list(hosts),www_redirect=False)
