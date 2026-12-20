from urllib.parse import urlsplit
from itertools import islice
import re
from starlette.middleware.cors import CORSMiddleware
from .core import ServiceProvider

def _items(values,limit):
    if isinstance(values,(str,bytes)):raise ValueError("Expected collection")
    rows=tuple(islice(values,limit+1))
    if len(rows)>limit or any(not isinstance(v,str) or not 1<=len(v)<=512 for v in rows):raise ValueError("Invalid CORS inventory")
    return rows

class CorsPolicyProvider(ServiceProvider):
    def __init__(self,origins,*,methods=("GET",),headers=(),credentials=False,max_age=600):
        origins=_items(origins,100)
        methods=_items(methods,32)
        headers=_items(headers,128)
        if not origins or not methods or type(credentials) is not bool or type(max_age) is not int or not 0<=max_age<=86400:raise ValueError("Invalid CORS configuration")
        for origin in origins:
            if any(ord(c)<33 or ord(c)>126 for c in origin) or "\\" in origin or "?" in origin or "#" in origin:raise ValueError("Explicit origin required")
            p=urlsplit(origin)
            if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path or "%" in p.netloc or p.port==0 or p.netloc.endswith(":"):raise ValueError("Explicit origin required")
        if any(not re.fullmatch(r"[A-Z]+",m) and m!="*" for m in methods) or any(not re.fullmatch(r"[!#$%&'+.^_|~0-9A-Za-z*-]+",h) for h in headers):raise ValueError("Invalid CORS method or header")
        self.options=dict(allow_origins=list(dict.fromkeys(origins)),allow_methods=list(dict.fromkeys(methods)),allow_headers=list(dict.fromkeys(headers)),allow_credentials=credentials,max_age=max_age)
    def boot(self,app):
        if app.settings.cors_origins:raise ValueError("Disable built-in CORS before installing policy")
        app.add_middleware(CORSMiddleware,**self.options)
