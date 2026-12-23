"""Serve explicitly public, non-personalized bytes as identity or gzip.

Do not use for authenticated, secret-bearing, or reflected user content.
"""
import gzip
import re
from starlette.responses import Response
from .http_accept_encoding_quality import encoding_negotiated_quality
from .http_conditional import strong_etag,conditional_status,conditional_headers

def public_encoding_budget(data,maximum):
    if type(maximum) is not int or not 1<=maximum<=67108864 or type(data) is not bytes or len(data)>maximum: raise ValueError("Invalid public representation")
    return len(data)

def public_encoding_media_type(media_type):
    if not isinstance(media_type,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",media_type): raise ValueError("Invalid media type")
    if media_type.lower() in ("text/event-stream","multipart/byteranges"): raise ValueError("Unsupported media type")
    return media_type

def public_encoding_gzip(data,*,maximum=1048576,level=6):
    public_encoding_budget(data,maximum)
    if type(level) is not int or not 1<=level<=9: raise ValueError("Invalid compression level")
    return gzip.compress(data,compresslevel=level,mtime=0)

def public_encoding_variants(data,*,maximum=1048576,level=6,minimum=256):
    public_encoding_budget(data,maximum)
    if type(minimum) is not int or not 0<=minimum<=maximum: raise ValueError("Invalid minimum")
    compressed=public_encoding_gzip(data,maximum=maximum,level=level)
    return {"identity":data,"gzip":compressed} if len(data)>=minimum and len(compressed)<len(data) else {"identity":data}

def public_encoding_select(accept,variants):
    if not isinstance(variants,dict) or not variants or not variants.keys()<={"gzip","identity"} or any(type(v) is not bytes for v in variants.values()): raise ValueError("Invalid variants")
    # Prefer gzip only when explicitly requested at an equal or higher quality.
    order=("identity","gzip") if accept is None else ("gzip","identity")
    choices=[(k,encoding_negotiated_quality(accept,k)) for k in order if k in variants]
    key,q=max(choices,key=lambda pair:pair[1])
    return key if q>0 else None

def public_encoding_cache_control(max_age):
    if type(max_age) is not int or not 0<=max_age<=31536000: raise ValueError("Invalid max-age")
    return "public, max-age="+str(max_age)

def public_encoding_headers(name,body,*,max_age=0):
    if name not in ("gzip","identity") or type(body) is not bytes: raise ValueError("Invalid representation")
    headers={"Vary":"Accept-Encoding","ETag":strong_etag(body),"Cache-Control":public_encoding_cache_control(max_age),"Content-Length":str(len(body))}
    if name=="gzip": headers["Content-Encoding"]="gzip"
    return headers

def public_encoding_plan(data,accept,*,request_headers=None,method="GET",maximum=1048576,minimum=256,level=6,max_age=0):
    if method not in ("GET","HEAD"): raise ValueError("Expected GET or HEAD")
    public_encoding_cache_control(max_age)
    incoming=conditional_headers(request_headers or {})
    variants=public_encoding_variants(data,maximum=maximum,minimum=minimum,level=level)
    if "gzip" not in variants and encoding_negotiated_quality(accept,"identity")==0 and encoding_negotiated_quality(accept,"gzip")>0:
        variants["gzip"]=public_encoding_gzip(data,maximum=maximum,level=level)
    name=public_encoding_select(accept,variants)
    if name is None: return {"status":406,"body":b"","headers":{"Vary":"Accept-Encoding","Cache-Control":"no-store"}}
    body=variants[name];headers=public_encoding_headers(name,body,max_age=max_age)
    status=conditional_status(method,incoming,headers["ETag"])
    if status!=200:
        headers.pop("Content-Length")
        headers.pop("Content-Encoding",None)
        if status==412: headers["Cache-Control"]="no-store"
    return {"status":status,"headers":headers,"body":body if method=="GET" and status==200 else b""}

def public_encoded_response(data,accept,*,media_type="application/octet-stream",confirmed_public=False,**options):
    if confirmed_public is not True: raise PermissionError("Explicit public representation required")
    public_encoding_media_type(media_type)
    plan=public_encoding_plan(data,accept,**options)
    return Response(plan["body"],status_code=plan["status"],headers=plan["headers"],media_type=media_type if plan["status"]==200 else None)

def public_encoding_scope(data,scope,*,confirmed_public=False,**options):
    from itertools import islice
    if scope.get("type")!="http": raise ValueError("Expected HTTP scope")
    rows=tuple(islice(scope.get("headers",()),101))
    if len(rows)>100: raise ValueError("Too many headers")
    headers={}
    for name,value in rows:
        name=name.decode("ascii").lower()
        if name in ("authorization","cookie"): raise PermissionError("Personalized request")
        if name in ("accept-encoding","if-match","if-none-match"):
            if name in headers: raise ValueError("Ambiguous header")
            headers[name]=value.decode("ascii")
    return public_encoded_response(data,headers.pop("accept-encoding",None),request_headers=headers,method=scope.get("method"),confirmed_public=confirmed_public,**options)
