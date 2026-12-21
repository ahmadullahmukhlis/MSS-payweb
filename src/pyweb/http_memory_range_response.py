"""Serve already authorized in-memory bytes with conditional GET/HEAD semantics."""
from starlette.responses import Response
from .http_range import range_decision, range_headers, full_headers, unsatisfied_range
from .http_conditional import strong_etag, conditional_status

def bytes_response(data, *, method="GET", headers=None, media_type="application/octet-stream", maximum=10485760):
    if type(maximum) is not int or not 0 <= maximum <= 67108864:
        raise ValueError("Invalid byte limit")
    if type(data) is not bytes or len(data) > maximum:
        raise ValueError("Invalid response bytes")
    if method not in ("GET", "HEAD"):
        raise ValueError("Expected GET or HEAD")
    incoming = {}
    for key, value in (headers or {}).items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("Invalid request header")
        key = key.lower()
        if key in incoming or len(value) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in value):
            raise ValueError("Invalid request header")
        incoming[key] = value
    tag = strong_etag(data)
    outgoing = {"ETag": tag, "Cache-Control": "private, no-cache"}
    status = conditional_status(method, incoming, tag)
    if status != 200:
        return Response(status_code=status, headers=outgoing)
    if method == "HEAD":
        outgoing.update(full_headers(len(data)))
        return Response(b"", headers=outgoing, media_type=media_type)
    status, span = range_decision(incoming.get("range"), len(data), if_range=incoming.get("if-range"), tag=tag)
    if status == 416:
        outgoing.update({"Content-Range": unsatisfied_range(len(data)), "Accept-Ranges": "bytes"})
        return Response(status_code=416, headers=outgoing)
    if span is None:
        outgoing.update(full_headers(len(data)))
        body = data
    else:
        outgoing.update(range_headers(span, len(data)))
        body = data[span.start:span.end + 1]
    return Response(body, status_code=status, headers=outgoing, media_type=media_type)

def response_byte_limit(data,maximum):
    if type(maximum) is not int or not 0<=maximum<=67108864 or type(data) is not bytes or len(data)>maximum:
        raise ValueError("Invalid response bytes")
    return len(data)


def response_request_headers(headers):
    from itertools import islice
    result={}
    rows=tuple(islice(headers,101))
    if len(rows)>100:raise ValueError("Header budget exceeded")
    for key,value in rows:
        if not isinstance(key,bytes) or not isinstance(value,bytes):raise ValueError("Expected ASGI headers")
        name=key.decode("ascii").lower()
        if name in {"range","if-range","if-match","if-none-match","if-modified-since","if-unmodified-since"}:
            if name in result:raise ValueError("Ambiguous request header")
            result[name]=value.decode("ascii")
    return result


def response_request_method(scope):
    method=scope.get("method")
    if scope.get("type")!="http" or method not in ("GET","HEAD"):raise ValueError("Expected HTTP GET or HEAD")
    return method


def bytes_response_scope(data,scope,**options):
    return bytes_response(data,method=response_request_method(scope),headers=response_request_headers(scope.get("headers",())),**options)


def bytes_response_authorized(data,*,actor,authorize,resource,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,resource) is not True:
        raise PermissionError("Response denied")
    return bytes_response(data,**options)


def bytes_response_loaded(loader,*,actor,authorize,resource,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,resource) is not True:
        raise PermissionError("Response denied")
    return bytes_response(sync_call(loader,resource),**options)


def response_cache_policy(value):
    if value not in ("private, no-cache","private, no-store","no-store"):raise ValueError("Invalid cache policy")
    return value


def bytes_response_private(data,*,cache_control="private, no-store",**options):
    policy=response_cache_policy(cache_control)
    response=bytes_response(data,**options)
    response.headers["Cache-Control"]=policy
    return response


def response_attachment_name(name):
    from urllib.parse import quote
    if not isinstance(name,str) or not 1<=len(name)<=255 or name in (".","..") or any(ord(c)<32 or ord(c)==127 or c in "/\\" for c in name):
        raise ValueError("Invalid attachment name")
    return "attachment; filename*=UTF-8''"+quote(name,safe="")


def bytes_response_attachment(data,filename,**options):
    disposition=response_attachment_name(filename)
    response=bytes_response(data,**options)
    if response.status_code in (200,206):response.headers["Content-Disposition"]=disposition
    return response
