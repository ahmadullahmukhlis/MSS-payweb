from urllib.parse import urlsplit
from .ai import OpenAICompatible
def checked_provider(base_url,api_key,model,*,allowed_origins,**options):
    def origin(value):
        if not isinstance(value,str) or any(ord(c)<=32 or ord(c)==127 for c in value) or "\\" in value:raise ValueError("Invalid provider URL")
        p=urlsplit(value)
        if not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment or p.scheme!="https":raise ValueError("HTTPS provider required")
        return (p.scheme,p.hostname.lower(),p.port or 443)
    if origin(base_url) not in {origin(v) for v in allowed_origins}:raise ValueError("Provider origin not allowed")
    if not isinstance(api_key,str) or not api_key:raise ValueError("Credential required")
    if options.get("client") is not None and options["client"].follow_redirects:raise ValueError("Redirects must be disabled")
    return OpenAICompatible(base_url,api_key,model,**options)
