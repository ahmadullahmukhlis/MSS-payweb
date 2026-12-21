import re

def merge_vary(existing: str, *names: str) -> str:
    tokens=[v.strip() for v in existing.split(',') if v.strip()]+list(names)
    if any(not isinstance(v,str) or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+",v) for v in tokens): raise ValueError('Invalid header name')
    if '*' in tokens: return '*'
    seen=set(); result=[]
    for token in tokens:
        if token.lower() not in seen:
            seen.add(token.lower()); result.append(token)
    return ', '.join(result)

def vary_fields(value):
    if not isinstance(value, str) or len(value) > 8192:
        raise ValueError("Invalid Vary header")
    if not value.strip():
        return ()
    merged = merge_vary(value)
    if not merged:
        raise ValueError("Invalid Vary header")
    return tuple(v.lower() for v in merged.split(", "))

def varies_on(value, name):
    normalized = vary_fields(merge_vary("", name))
    if len(normalized) != 1 or normalized[0] == "*":
        raise ValueError("Expected field name")
    fields = vary_fields(value)
    return "*" in fields or normalized[0] in fields

def vary_is_wildcard(value):
    return vary_fields(value) == ("*",)

def vary_equal(left, right):
    return set(vary_fields(left)) == set(vary_fields(right))

def vary_missing(value, required):
    fields = vary_fields(value)
    needed = vary_fields(merge_vary("", *required))
    return () if "*" in fields else tuple(k for k in needed if k not in fields)

def remove_vary(value, *names):
    fields = vary_fields(value)
    removed = set(vary_fields(merge_vary("", *names)))
    if "*" in removed:
        raise ValueError("Wildcard cannot be selectively removed")
    if "*" in fields:
        return "*"
    return ", ".join(k for k in fields if k not in removed)

def vary_union(left, right):
    return merge_vary(left, *vary_fields(right))

def vary_intersection(left, right):
    a, b = vary_fields(left), vary_fields(right)
    if "*" in a:
        return ", ".join(b)
    if "*" in b:
        return ", ".join(a)
    return ", ".join(k for k in a if k in b)

def vary_cache_key(value, headers):
    """Return normalized field names and ordered raw values; None for wildcard."""
    fields = vary_fields(value)
    if "*" in fields:
        return None
    from collections.abc import Mapping
    if not isinstance(headers, Mapping):
        raise TypeError("Expected mapping")
    normalized = {}
    for key, raw in headers.items():
        name = vary_fields(merge_vary("", key))
        if len(name) != 1 or name[0] == "*" or name[0] in normalized:
            raise ValueError("Invalid or duplicate header")
        values = (raw,) if isinstance(raw, str) else raw
        if not isinstance(values, (list, tuple)) or any(not isinstance(v, str) or "\r" in v or "\n" in v for v in values):
            raise ValueError("Invalid header values")
        normalized[name[0]] = tuple(values)
    return tuple((k, normalized.get(k)) for k in sorted(fields))

def vary_matches(value, stored_headers, request_headers):
    a = vary_cache_key(value, stored_headers)
    return a is not None and a == vary_cache_key(value, request_headers)
