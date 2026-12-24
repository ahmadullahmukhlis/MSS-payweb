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


def cache_delta(header,name):
    if not isinstance(name,str) or not name:
        raise ValueError("Invalid cache directive")
    fields=parse_directives(header)
    return age_seconds(fields[name]) if name in fields else None

def cache_stale_age(header,age,*,shared=False):
    _seconds(age)
    maximum=cache_max_age(header,shared=shared)
    return None if maximum is None else max(0,age-maximum)

def cache_can_serve_stale_on_error(header,age,*,shared=False):
    stale=cache_stale_age(header,age,shared=shared)
    allowance=cache_delta(header,"stale-if-error")
    return bool(cache_is_storable(header,shared=shared) and not cache_requires_revalidation(header,shared=shared) and stale is not None and allowance is not None and stale<=allowance)

def cache_can_revalidate_in_background(header,age,*,shared=False):
    stale=cache_stale_age(header,age,shared=shared)
    allowance=cache_delta(header,"stale-while-revalidate")
    return bool(cache_is_storable(header,shared=shared) and not cache_requires_revalidation(header,shared=shared) and not cache_is_fresh(header,age,shared=shared) and stale is not None and allowance is not None and stale<=allowance)

def cache_request_no_store(header):
    return "no-store" in parse_directives(header) if header else False

def cache_request_only_cached(header):
    return "only-if-cached" in parse_directives(header) if header else False

def cache_request_requires_origin(header):
    if not header: return False
    return "no-cache" in parse_directives(header)

def cache_request_accepts_fresh(request_header,response_header,age,*,shared=False):
    if not cache_is_fresh(response_header,age,shared=shared):
        return False
    fields=parse_directives(request_header) if request_header else {}
    if "no-cache" in fields: return False
    if "max-age" in fields and age>age_seconds(fields["max-age"]): return False
    if "min-fresh" in fields and cache_remaining(response_header,age,shared=shared)<age_seconds(fields["min-fresh"]): return False
    return True

def cache_response_policy(response_header,age,*,request_header=None,shared=False,origin_error=False):
    """Return a conservative reuse decision, honoring request directives."""
    if type(origin_error) is not bool or type(shared) is not bool:
        raise TypeError("Expected boolean cache policy")
    _seconds(age)
    request = parse_directives(request_header) if request_header else {}
    response = parse_directives(response_header)
    fallback = "gateway-timeout" if "only-if-cached" in request else "origin"
    if "no-store" in request or "no-cache" in request or "no-store" in response or "no-cache" in response:
        return fallback
    if shared and "private" in response:
        return fallback
    if cache_request_accepts_fresh(request_header,response_header,age,shared=shared):
        return "fresh"
    lifetime = cache_max_age(response_header,shared=shared)
    if lifetime is None or age < lifetime:
        return fallback
    if "max-age" in request and age > age_seconds(request["max-age"]):
        return fallback
    if "min-fresh" in request and age_seconds(request["min-fresh"]) > 0:
        return fallback
    if cache_requires_revalidation(response_header,shared=shared):
        return fallback
    stale = age-lifetime
    if "max-stale" in request:
        allowance = request["max-stale"]
        if allowance is True or stale <= age_seconds(allowance):
            return "max-stale"
        return fallback
    if origin_error and cache_can_serve_stale_on_error(response_header,age,shared=shared):
        return "stale-if-error"
    if "only-if-cached" not in request and cache_can_revalidate_in_background(response_header,age,shared=shared):
        return "stale-while-revalidate"
    return fallback

def cache_vary_names(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid Vary")
    if not value.strip(): return ()
    result=vary_header(*(v.strip() for v in value.split(",")))
    return tuple(v.strip() for v in result.split(","))
