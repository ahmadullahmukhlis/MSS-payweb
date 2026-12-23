"""Serve pre-authorized bytes using bounded HTTP byte ranges."""
import re
import secrets
from starlette.responses import Response
from .http_range import ByteRange,content_range,unsatisfied_range
from .http_range_suffix import resolve_byte_range
from .http_conditional import strong_etag,conditional_status,conditional_headers,strong_match

def multi_range_limits(*,maximum_ranges=16,maximum_bytes=10485760):
    if type(maximum_ranges) is not int or not 1<=maximum_ranges<=32 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=67108864: raise ValueError("Invalid range budget")
    return maximum_ranges,maximum_bytes

def multi_range_parse(value,size,*,maximum_ranges=16):
    multi_range_limits(maximum_ranges=maximum_ranges)
    if not isinstance(value,str) or not value.isascii() or not 1<=len(value)<=2048 or not value.startswith("bytes=") or type(size) is not int or not 0<=size<2**63: raise ValueError("Invalid Range")
    parts=value[6:].split(",")
    if len(parts)>maximum_ranges: raise ValueError("Too many ranges")
    result=[]
    for part in parts:
        part=part.strip(" \t")
        if not re.fullmatch(r"(?:[0-9]{1,19}-[0-9]{0,19}|-[0-9]{1,19})",part): raise ValueError("Invalid range member")
        row=resolve_byte_range("bytes="+part,size)
        if row is not None: result.append(ByteRange(*row))
    return tuple(result)

def multi_range_merge(spans,size):
    if not isinstance(spans,(tuple,list)) or len(spans)>32 or any(not isinstance(s,ByteRange) or type(s.start) is not int or type(s.end) is not int or not 0<=s.start<=s.end<size for s in spans): raise ValueError("Invalid ranges")
    result=[]
    for s in sorted(spans,key=lambda s:(s.start,s.end)):
        if result and s.start<=result[-1].end+1: result[-1]=ByteRange(result[-1].start,max(s.end,result[-1].end))
        else: result.append(s)
    return tuple(result)

def multi_range_plan(value,size,**limits):
    count,maximum=multi_range_limits(**limits)
    spans=multi_range_merge(multi_range_parse(value,size,maximum_ranges=count),size)
    total=sum(s.length for s in spans)
    if total>maximum: raise ValueError("Range byte budget exceeded")
    return {"ranges":spans,"bytes":total,"satisfiable":bool(spans)}

def multi_range_media_type(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",value): raise ValueError("Invalid media type")
    return value

def multi_range_boundary(data):
    if type(data) is not bytes: raise TypeError("Expected bytes")
    for _ in range(8):
        boundary="pyweb-"+secrets.token_hex(24)
        if boundary.encode("ascii") not in data: return boundary
    raise RuntimeError("Boundary unavailable")

def multi_range_part(data,span,boundary,media_type):
    multi_range_media_type(media_type)
    if not isinstance(boundary,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,70}",boundary): raise ValueError("Invalid boundary")
    if type(data) is not bytes: raise TypeError("Expected bytes")
    if not isinstance(span,ByteRange) or not 0<=span.start<=span.end<len(data): raise ValueError("Invalid part")
    return ("--"+boundary+"\r\nContent-Type: "+media_type+"\r\nContent-Range: "+content_range(span,len(data))+"\r\n\r\n").encode("ascii")+data[span.start:span.end+1]+b"\r\n"

def multi_range_body(data,spans,media_type,*,maximum_bytes=10485760):
    multi_range_limits(maximum_bytes=maximum_bytes)
    if type(data) is not bytes or not 1<=len(spans)<=32: raise ValueError("Invalid range body")
    spans=multi_range_merge(spans,len(data))
    if sum(s.length for s in spans)>maximum_bytes: raise ValueError("Range byte budget exceeded")
    boundary=multi_range_boundary(data)
    body=b"".join(multi_range_part(data,s,boundary,media_type) for s in spans)+("--"+boundary+"--\r\n").encode("ascii")
    if len(body)>maximum_bytes: raise ValueError("Multipart overhead exceeds budget")
    return body,"multipart/byteranges; boundary="+boundary

def multi_range_response(data,*,range_header=None,if_range=None,headers=None,method="GET",media_type="application/octet-stream",maximum=10485760,maximum_ranges=16):
    multi_range_limits(maximum_ranges=maximum_ranges,maximum_bytes=maximum)
    if type(data) is not bytes or len(data)>maximum or method not in ("GET","HEAD"): raise ValueError("Invalid representation")
    multi_range_media_type(media_type)
    tag=strong_etag(data)
    outgoing={"ETag":tag,"Cache-Control":"private, no-cache","Accept-Ranges":"bytes"}
    status=conditional_status(method,conditional_headers(headers or {}),tag)
    if status!=200: return Response(status_code=status,headers=outgoing)
    if method=="HEAD" or range_header is None or if_range is not None and not strong_match(if_range,tag):
        outgoing["Content-Length"]=str(len(data))
        return Response(data if method=="GET" else b"",headers=outgoing,media_type=media_type)
    try: plan=multi_range_plan(range_header,len(data),maximum_ranges=maximum_ranges,maximum_bytes=maximum)
    except ValueError:
        # Malformed or excessive range sets are ignored, rather than amplified.
        return Response(data,headers=outgoing,media_type=media_type)
    if not plan["satisfiable"]:
        outgoing["Content-Range"]=unsatisfied_range(len(data))
        return Response(status_code=416,headers=outgoing)
    spans=plan["ranges"]
    if len(spans)==1:
        s=spans[0];outgoing["Content-Range"]=content_range(s,len(data))
        return Response(data[s.start:s.end+1],status_code=206,headers=outgoing,media_type=media_type)
    try: body,kind=multi_range_body(data,spans,media_type,maximum_bytes=maximum)
    except ValueError: return Response(data,headers=outgoing,media_type=media_type)
    return Response(body,status_code=206,headers=outgoing,media_type=kind)

def multi_range_authorized(loader,resource,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,resource) is not True: raise PermissionError("Resource denied")
    if not callable(loader): raise TypeError("Expected loader")
    return multi_range_response(sync_call(loader,resource),**options)
