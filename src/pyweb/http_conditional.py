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
    if not isinstance(value,str) or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):raise ValueError("Invalid ETag list")
    if value.strip(" \t")=="*": return ("*",)
    pattern=r'(?:W/)?"[!#-~\x80-\xff]*"'
    if not re.fullmatch(pattern+r'(?:[ \t]*,[ \t]*'+pattern+r')*',value.strip(" \t")): raise ValueError("Invalid ETag list")
    return tuple(re.findall(pattern,value))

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
