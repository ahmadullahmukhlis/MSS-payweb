from datetime import datetime, timezone
from email.utils import parsedate_to_datetime, format_datetime
import hashlib, re

def strong_etag(data):
    return '"'+hashlib.sha256(data).hexdigest()+'"'

def weak_etag(data):
    return 'W/'+strong_etag(data)

def http_date(value):
    if value.utcoffset() is None: raise ValueError("Expected aware datetime")
    return format_datetime(value.astimezone(timezone.utc),usegmt=True)

def parse_http_date(value):
    try: result=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError,IndexError): return None
    return result.astimezone(timezone.utc) if result and result.utcoffset() is not None else None

def parse_etags(value):
    if not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):raise ValueError("Invalid ETag list")
    if value.strip(" \t")=="*": return ("*",)
    pattern=r'(?:W/)?"[!#-~\x80-\xff]*"'
    if not re.fullmatch(pattern+r'(?:[ \t]*,[ \t]*'+pattern+r')*',value.strip(" \t")): raise ValueError("Invalid ETag list")
    tags=tuple(re.findall(pattern,value))
    if len(tags)>128:raise ValueError("ETag inventory exceeds budget")
    return tags

def strong_match(left,right):
    return isinstance(left,str) and isinstance(right,str) and left==right and re.fullmatch(r'"[!#-~\x80-\xff]*"',left) is not None

def weak_match(left,right):
    return isinstance(left,str) and isinstance(right,str) and strong_match(left.removeprefix("W/"),right.removeprefix("W/"))

def if_match(header,tag):
    tags=parse_etags(header)
    return tag is not None and ("*" in tags or any(strong_match(t,tag) for t in tags))

def if_none_match(header,tag):
    tags=parse_etags(header)
    return tag is None or not ("*" in tags or any(weak_match(t,tag) for t in tags))

def if_modified_since(header,modified):
    stamp=parse_http_date(header)
    return stamp is None or modified.replace(microsecond=0)>stamp

def if_unmodified_since(header,modified):
    stamp=parse_http_date(header)
    return stamp is None or modified.replace(microsecond=0)<=stamp

def conditional_status(method,headers,tag,modified=None):
    headers={k.lower():v for k,v in headers.items()}
    safe=method.upper() in ("GET","HEAD")
    if "if-match" in headers and not if_match(headers["if-match"],tag): return 412
    if "if-match" not in headers and modified and "if-unmodified-since" in headers and not if_unmodified_since(headers["if-unmodified-since"],modified): return 412
    if "if-none-match" in headers:
        if not if_none_match(headers["if-none-match"],tag): return 304 if safe else 412
    elif safe and modified and "if-modified-since" in headers and not if_modified_since(headers["if-modified-since"],modified): return 304
    return 200

def etag_for_response(response,*,weak=False):
    if type(weak) is not bool or not isinstance(getattr(response,"body",None),bytes): raise ValueError("Invalid response body")
    tag=weak_etag(response.body) if weak else strong_etag(response.body)
    response.headers["ETag"]=tag
    return response

def conditional_headers(headers):
    from collections.abc import Mapping
    if not isinstance(headers,Mapping) or len(headers)>1000: raise ValueError("Invalid headers")
    result={}
    for k,v in headers.items():
        if not isinstance(k,str) or not isinstance(v,str): raise ValueError("Invalid header")
        key=k.lower()
        if key in ("if-match","if-none-match","if-modified-since","if-unmodified-since"):
            if key in result or len(v)>8192: raise ValueError("Ambiguous conditional header")
            result[key]=v
    return result

def conditional_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    result={}
    for name,value in rows:
        key=name.decode("ascii").lower()
        if key in ("if-match","if-none-match","if-modified-since","if-unmodified-since"):
            if key in result: raise ValueError("Ambiguous conditional header")
            result[key]=value.decode("latin-1")
    return conditional_headers(result)

def conditional_report(method,headers,tag,modified=None):
    from .http_methods import normalize_method
    method=normalize_method(method)
    code=conditional_status(method,conditional_headers(headers),tag,modified)
    return {"status":code,"proceed":code==200,"not_modified":code==304,"precondition_failed":code==412}

def conditional_require(method,headers,tag,modified=None):
    from fastapi import HTTPException
    report=conditional_report(method,headers,tag,modified)
    if report["status"]==412: raise HTTPException(412,"Precondition failed")
    return report["status"]

def require_write_precondition(method,headers,tag,modified=None):
    from fastapi import HTTPException
    from .http_methods import normalize_method
    method=normalize_method(method)
    headers=conditional_headers(headers)
    if method not in ("GET","HEAD","OPTIONS") and not ("if-match" in headers or "if-unmodified-since" in headers or "if-none-match" in headers): raise HTTPException(428,"Precondition required")
    return conditional_require(method,headers,tag,modified)

def conditional_response(data,method,headers,*,modified=None,media_type="application/octet-stream",weak=False):
    from starlette.responses import Response
    if not isinstance(data,bytes) or type(weak) is not bool or method not in ("GET","HEAD"): raise ValueError("Invalid representation")
    tag=weak_etag(data) if weak else strong_etag(data)
    status=conditional_report(method,headers,tag,modified)["status"]
    output={"ETag":tag}
    if modified is not None: output["Last-Modified"]=http_date(modified)
    if status==200: output["Content-Length"]=str(len(data))
    return Response(data if status==200 and method=="GET" else b"",status_code=status,headers=output,media_type=media_type)

def if_range_matches(value,tag,modified=None):
    if not isinstance(value,str) or len(value)>8192: return False
    if value.startswith('"') or value.startswith("W/"): return strong_match(value,tag)
    stamp=parse_http_date(value)
    return stamp is not None and modified is not None and modified.replace(microsecond=0)==stamp

def validator_headers(tag,modified=None):
    if not isinstance(tag,str) or parse_etags(tag)!=(tag,) or tag=="*": raise ValueError("Invalid validator")
    result={"ETag":tag}
    if modified is not None: result["Last-Modified"]=http_date(modified)
    return result

def apply_validators(response,tag,modified=None):
    for k,v in validator_headers(tag,modified).items(): response.headers[k]=v
    return response
