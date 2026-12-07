from dataclasses import dataclass
import re
def parse_directives(value):
    result={}
    for item in value.split(","):
        key,sep,val=item.strip().partition("=")
        key=key.lower()
        if not re.fullmatch(r"[a-z][a-z0-9_-]*",key) or key in result:raise ValueError("Invalid directive")
        result[key]=val.strip('"') if sep else True
    return result
def age_seconds(value):
    if not isinstance(value,str) or not value.isascii() or not value.isdigit():raise ValueError("Invalid age")
    return int(value)
def _seconds(value):
    if type(value) is not int or value<0:raise ValueError("Invalid seconds")
    return str(value)
def public_cache(seconds):return "public, max-age="+_seconds(seconds)
def private_cache(seconds):return "private, max-age="+_seconds(seconds)
def no_store():return "no-store"
def no_cache():return "no-cache"
def immutable_cache(seconds):return public_cache(seconds)+", immutable"
def stale_while_revalidate(seconds,stale):return public_cache(seconds)+", stale-while-revalidate="+_seconds(stale)
def stale_if_error(seconds,stale):return public_cache(seconds)+", stale-if-error="+_seconds(stale)
def shared_cache(seconds,shared):return public_cache(seconds)+", s-maxage="+_seconds(shared)
def freshness_remaining(max_age,age):return max(0,int(_seconds(max_age))-int(_seconds(age)))
def vary_header(*names):
    if any(not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+",n) for n in names):raise ValueError("Invalid header name")
    if "*" in names:return "*"
    return ", ".join(dict.fromkeys(n.lower() for n in names))
