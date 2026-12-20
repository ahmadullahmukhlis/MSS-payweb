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
