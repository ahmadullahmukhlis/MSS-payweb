"""Conservative same-origin Content-Location URI-reference helpers."""
from urllib.parse import urlsplit,urljoin
import re

def _split(value):
    if not isinstance(value,str) or not value or len(value)>4096 or not value.isascii() or any(ord(c)<=32 or ord(c)==127 or c in '\\<>"' for c in value) or re.search(r"%(?![0-9a-fA-F]{2})",value):
        raise ValueError("Invalid URI reference")
    p=urlsplit(value)
    if "#" in value or p.username is not None or p.password is not None or (p.scheme and p.scheme.lower() not in ("http","https")): raise ValueError("Unsupported URI reference")
    if p.scheme and not p.netloc: raise ValueError("Missing authority")
    if p.netloc:
        if not p.hostname: raise ValueError("Missing host")
        _=p.port
    return p

def validate_location(value):
    _split(value)
    return value

def location_origin(value):
    p=_split(value)
    if not p.scheme or not p.netloc: raise ValueError("Absolute URI required")
    return p.scheme.lower(),p.hostname.lower(),p.port if p.port is not None else (443 if p.scheme=="https" else 80)

def resolve_location(base,value):
    location_origin(base); _split(value)
    resolved=urljoin(base,value)
    if location_origin(resolved)!=location_origin(base): raise ValueError("Cross-origin location")
    return resolved

def location_path(base,value): return urlsplit(resolve_location(base,value)).path

def location_query(base,value): return urlsplit(resolve_location(base,value)).query

def location_absolute(value):
    p=_split(value)
    return bool(p.scheme and p.netloc)

def location_same_origin(base,value):
    try: resolve_location(base,value)
    except ValueError: return False
    return True

def location_same_resource(base,left,right):
    a,b=map(urlsplit,(resolve_location(base,left),resolve_location(base,right)))
    return (a.path or "/",a.query)==(b.path or "/",b.query)

def location_headers(base,value):
    resolve_location(base,value)
    return {"Content-Location":value}

def optional_location(base,value):
    location_origin(base)
    return None if value is None else resolve_location(base,value)

def content_location_from_headers(base,headers):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    values=[v.decode("ascii") for k,v in rows if k.lower()==b"content-location"]
    if len(values)>1:raise ValueError("Ambiguous Content-Location")
    return optional_location(base,values[0] if values else None)

def content_location_response(response,base,value):
    response.headers["Content-Location"]=location_headers(base,value)["Content-Location"]
    return response

def content_location_require(base,headers):
    value=content_location_from_headers(base,headers)
    if value is None:raise ValueError("Content-Location required")
    return value

def content_location_matches(base,headers,resource):
    value=content_location_from_headers(base,headers)
    return value is not None and location_same_resource(base,value,resource)

def content_location_remove(response):
    if "Content-Location" in response.headers:del response.headers["Content-Location"]
    return response
