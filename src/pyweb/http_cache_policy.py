from dataclasses import dataclass
import re
def parse_directives(value):
    if not isinstance(value,str) or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):
        raise ValueError("Invalid directive")
    token=r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+"
    pattern=re.compile(r'\s*('+token+r')\s*(?:=\s*('+token+r'|"(?:[^"\\\r\n]|\\[\t\x20-\x7e])*"))?\s*(,|$)')
    result={}
    pos=0
    while pos<len(value):
        match=pattern.match(value,pos)
        if not match or match.end()==pos:raise ValueError("Invalid directive")
        key,raw,separator=match.groups()
        key=key.lower()
        if key in result:raise ValueError("Duplicate directive")
        result[key]=True if raw is None else re.sub(r'\\(.)',r'\1',raw[1:-1]) if raw.startswith('"') else raw
        pos=match.end()
        if separator and not value[pos:].strip():raise ValueError("Invalid directive")
    if not result:raise ValueError("Invalid directive")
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

def no_store_private():
    return 'private, no-store'

def revalidate_cache(seconds,*,public=False):
    if type(public) is not bool: raise TypeError('Expected boolean')
    return (public_cache if public else private_cache)(seconds)+', must-revalidate'

def proxy_revalidate_cache(seconds):
    return public_cache(seconds)+', proxy-revalidate'

def cache_max_age(header,*,shared=False):
    if type(shared) is not bool: raise TypeError('Expected boolean')
    fields=parse_directives(header)
    value=fields.get('s-maxage',fields.get('max-age')) if shared else fields.get('max-age')
    return None if value is None else age_seconds(value)

def cache_is_storable(header,*,shared=False):
    if type(shared) is not bool: raise TypeError('Expected boolean')
    fields=parse_directives(header)
    return 'no-store' not in fields and not (shared and 'private' in fields)

def cache_requires_revalidation(header,*,shared=False):
    if type(shared) is not bool: raise TypeError('Expected boolean')
    fields=parse_directives(header)
    return 'no-cache' in fields or 'must-revalidate' in fields or shared and ('proxy-revalidate' in fields or 's-maxage' in fields)

def cache_remaining(header,age,*,shared=False):
    _seconds(age);maximum=cache_max_age(header,shared=shared)
    return None if maximum is None else freshness_remaining(maximum,age)

def cache_is_fresh(header,age,*,shared=False):
    remaining=cache_remaining(header,age,shared=shared)
    return cache_is_storable(header,shared=shared) and 'no-cache' not in parse_directives(header) and remaining is not None and remaining>0

def vary_merge(value,*names):
    if not isinstance(value,str) or len(value)>8192: raise ValueError('Invalid Vary')
    return vary_header(*(v.strip() for v in value.split(',') if v.strip()),*names)

def cache_report(header,age,*,shared=False):
    return {'storable':cache_is_storable(header,shared=shared),'remaining':cache_remaining(header,age,shared=shared),'fresh':cache_is_fresh(header,age,shared=shared),'revalidate':cache_requires_revalidation(header,shared=shared)}
