from urllib.parse import urlsplit
from collections.abc import Mapping

def resource_links(links, *, maximum=20, https_only=False):
    if type(https_only) is not bool:raise ValueError('Invalid HTTPS policy')
    if not isinstance(links,Mapping) or type(maximum) is not int or maximum<1 or len(links)>maximum:
        raise ValueError("Invalid links")
    result={}
    for relation,url in links.items():
        if not isinstance(relation,str) or not relation.isidentifier() or not isinstance(url,str) or len(url)>2048:
            raise ValueError("Invalid resource link")
        if any(c.isspace() or ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in url):
            raise ValueError("Invalid link URL")
        parts=urlsplit(url)
        if parts.scheme not in ("https","http") or not parts.hostname or parts.username is not None or parts.password is not None:
            raise ValueError("Expected absolute HTTP URL")
        if https_only and parts.scheme!="https":raise ValueError("HTTPS required")
        if parts.port==0 or parts.netloc.endswith(":"):raise ValueError("Invalid port")
        result[relation]={"href":url}
    return result

def link_urls(links,**options):
    return {k:v["href"] for k,v in resource_links(links,**options).items()}

def link_select(links,*relations,**options):
    normalized=link_urls(links,**options)
    return {k:normalized[k] for k in relations if k in normalized}

def link_require(links,*relations,**options):
    normalized=link_urls(links,**options)
    if any(k not in normalized for k in relations): raise ValueError("Missing link relation")
    return {k:normalized[k] for k in relations}

def link_merge(left,right,**options):
    a,b=link_urls(left,**options),link_urls(right,**options)
    if a.keys() & b.keys(): raise ValueError("Duplicate link relation")
    return link_urls({**a,**b},**options)

def link_without(links,*relations,**options):
    return {k:v for k,v in link_urls(links,**options).items() if k not in relations}

def link_origin(url):
    from .http_forwarded_port import canonical_origin
    link_urls({"self":url})
    parts=urlsplit(url)
    return canonical_origin(parts.scheme+"://"+parts.netloc)

def link_same_origin(links,origin,**options):
    from .http_forwarded_port import canonical_origin
    normalized=link_urls(links,**options)
    origin=canonical_origin(origin)
    if any(link_origin(v)!=origin for v in normalized.values()): raise ValueError("External resource link")
    return normalized

def link_document(data,links,**options):
    if not isinstance(data,Mapping) or "links" in data: raise ValueError("Invalid resource document")
    return {**data,"links":resource_links(links,**options)}

def link_header(links,**options):
    return ", ".join(f'<{v}>; rel="{k}"' for k,v in link_urls(links,**options).items() if k.isascii())

def apply_link_header(response,links,**options):
    normalized=link_urls(links,**options)
    if any(not k.isascii() or not v.isascii() for k,v in normalized.items()): raise ValueError("Link header must be ASCII")
    if "Link" in response.headers: raise ValueError("Link header already exists")
    response.headers["Link"]=link_header(normalized,**options)
    return response
