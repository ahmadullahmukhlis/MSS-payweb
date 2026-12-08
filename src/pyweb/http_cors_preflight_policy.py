from urllib.parse import urlsplit
from starlette.middleware.cors import CORSMiddleware
from .core import ServiceProvider

class CorsPolicyProvider(ServiceProvider):
    def __init__(self,origins,*,methods=("GET",),headers=(),credentials=False,max_age=600):
        origins=tuple(origins)
        if not origins or len(origins)>100 or type(credentials) is not bool or type(max_age) is not int or not 0<=max_age<=86400:raise ValueError("Invalid CORS configuration")
        for origin in origins:
            p=urlsplit(origin)
            if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path or p.query or p.fragment:raise ValueError("Explicit origin required")
        self.options=dict(allow_origins=list(origins),allow_methods=list(methods),allow_headers=list(headers),allow_credentials=credentials,max_age=max_age)
    def boot(self,app):
        if app.settings.cors_origins:raise ValueError("Disable built-in CORS before installing policy")
        app.add_middleware(CORSMiddleware,**self.options)
