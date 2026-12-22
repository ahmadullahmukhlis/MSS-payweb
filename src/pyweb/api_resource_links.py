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

def resource_path_segments(segments):
    from itertools import islice
    from urllib.parse import quote
    if isinstance(segments,(str,bytes)):raise ValueError("Expected segments")
    rows=tuple(islice(segments,33))
    if len(rows)>32 or any(not isinstance(v,str) or not v or v in (".","..") or "/" in v or "\\" in v or "%" in v or len(v)>256 or any(ord(c)<32 for c in v) for v in rows):raise ValueError("Invalid path segment")
    return tuple(quote(v,safe="") for v in rows)

def resource_url(origin,segments,*,query=()):
    from urllib.parse import urlencode
    from itertools import islice
    from .http_forwarded_port import canonical_origin
    base=canonical_origin(origin)
    rows=tuple(islice(query,101))
    if len(rows)>100 or any(not isinstance(v,(list,tuple)) or len(v)!=2 or any(not isinstance(x,str) or len(x)>512 for x in v) for v in rows):raise ValueError("Invalid query")
    url=base.rstrip("/")+"/"+"/".join(resource_path_segments(segments))
    if rows:url+="?"+urlencode(rows)
    return link_urls({"self":url},https_only=True)["self"]

def resource_link_contract(origin,relations):
    if not isinstance(relations,dict) or len(relations)>20:raise ValueError("Invalid relations")
    return link_same_origin({k:resource_url(origin,v) for k,v in relations.items()},origin,https_only=True)

def resource_authorized_links(links,*,actor,authorize):
    from .orm_tools import sync_call
    rows=link_urls(links,https_only=True)
    if actor is None or not callable(authorize):raise PermissionError("Links denied")
    return {k:v for k,v in rows.items() if sync_call(authorize,actor,k,v) is True}

def resource_link_required(links,required,*,actor,authorize):
    return link_require(resource_authorized_links(links,actor=actor,authorize=authorize),*required)

def resource_action_link(origin,collection,identity,action):
    if not isinstance(collection,str) or not isinstance(action,str):raise ValueError("Invalid action")
    return resource_url(origin,[collection,str(identity),action])

def resource_link_response(data,links,*,actor,authorize):
    from starlette.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    rows=resource_authorized_links(links,actor=actor,authorize=authorize)
    response=JSONResponse(jsonable_encoder(link_document(data,rows)),headers={"Cache-Control":"no-store"})
    if rows:apply_link_header(response,rows)
    return response

def resource_link_changes(previous,current):
    a,b=link_urls(previous),link_urls(current)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def resource_link_digest(links):
    import hashlib,json
    return hashlib.sha256(json.dumps(link_urls(links),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def resource_link_confirm(links,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(resource_link_digest(links),expected):raise ValueError("Link contract changed")
    return link_urls(links)
