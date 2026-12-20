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
