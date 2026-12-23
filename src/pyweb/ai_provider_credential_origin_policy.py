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

def provider_https_origin(value,*,origin_only=False):
    from ipaddress import IPv6Address
    import re
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<=32 or ord(c)>126 for c in value) or "\\" in value or type(origin_only) is not bool: raise ValueError("Invalid provider URL")
    p=urlsplit(value)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment or origin_only and p.path not in ("","/"): raise ValueError("HTTPS origin required")
    host=p.hostname.lower()
    if ":" in host: host="["+str(IPv6Address(host))+"]"
    elif any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",s) for s in host.split(".")): raise ValueError("Invalid hostname")
    port=p.port
    if port is not None and not 1<=port<=65535: raise ValueError("Invalid port")
    return "https://"+host+(":"+str(port) if port not in (None,443) else "")

def provider_origin_inventory(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=100: raise ValueError("Invalid allowlist")
    rows=tuple(provider_https_origin(v,origin_only=True) for v in values)
    if len(set(rows))!=len(rows): raise ValueError("Duplicate origin")
    return rows

def provider_require_origin(value,allowed):
    origin=provider_https_origin(value)
    if origin not in provider_origin_inventory(allowed): raise ValueError("Provider origin denied")
    return origin

def provider_model_name(value):
    if not isinstance(value,str) or not 1<=len(value)<=200 or any(ord(c)<=32 or ord(c)>126 for c in value): raise ValueError("Invalid model name")
    return value

def provider_credential(value):
    if not isinstance(value,str) or not 1<=len(value)<=8192 or any(ord(c)<=32 or ord(c)>126 for c in value): raise ValueError("Invalid provider credential")
    return value

def provider_endpoint_report(base_url,model,*,allowed_origins,embedding_model=None):
    origin=provider_require_origin(base_url,allowed_origins)
    return {"origin":origin,"model":provider_model_name(model),"embedding_model":None if embedding_model is None else provider_model_name(embedding_model)}

def provider_origin_intersection(left,right):
    rows=set(provider_origin_inventory(left))&set(provider_origin_inventory(right))
    if not rows: raise ValueError("No shared provider origin")
    return tuple(sorted(rows))

def provider_origin_diff(before,after):
    a,b=map(lambda x:set(provider_origin_inventory(x)),(before,after))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def provider_checked_config(base_url,api_key,model,*,allowed_origins,embedding_model=None,client=None):
    provider_endpoint_report(base_url,model,allowed_origins=allowed_origins,embedding_model=embedding_model);provider_credential(api_key)
    return checked_provider(base_url,api_key,model,allowed_origins=allowed_origins,embedding_model=embedding_model,client=client)

def provider_require_same_origin(before,after):
    origin=provider_https_origin(before)
    if origin!=provider_https_origin(after): raise ValueError("Provider origin changed")
    return origin
