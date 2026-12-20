import re
import hashlib
_TAG=re.compile(r'(W/)?"[!#-~]*"\Z')

def parse_etag(value):
    if not isinstance(value,str) or len(value)>8192 or not _TAG.fullmatch(value):
        raise ValueError("Invalid entity tag")
    return value.startswith("W/"),value[3:-1] if value.startswith("W/") else value[1:-1]

def strong_match(left,right):
    a,x=parse_etag(left)
    b,y=parse_etag(right)
    return not a and not b and x==y

def weak_match(left,right):
    return parse_etag(left)[1]==parse_etag(right)[1]

def content_etag(data):
    if type(data) is not bytes:
        raise ValueError("Expected bytes")
    return '"'+hashlib.sha256(data).hexdigest()+'"'

def weaken_etag(value):
    weak,_=parse_etag(value)
    return value if weak else "W/"+value
