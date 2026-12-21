from enum import Enum
import re
def normalize_method(method):
    if not isinstance(method,str) or not method.isascii() or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}",method.upper()):raise ValueError("Invalid HTTP method")
    return method.upper()
def is_safe(method):return normalize_method(method) in ("GET","HEAD","OPTIONS","TRACE")
def is_idempotent(method):return normalize_method(method) in ("GET","HEAD","OPTIONS","TRACE","PUT","DELETE")
def allows_body(method):return normalize_method(method) not in ("HEAD","TRACE")
def status_allows_body(status):
    if type(status) is not int or not 100<=status<=599:raise ValueError("Invalid status")
    return not (100<=status<200 or status in (204,205,304))
def response_allows_body(method,status):
    method=normalize_method(method)
    allowed=status_allows_body(status)
    return allowed and method!="HEAD" and not (method=="CONNECT" and 200<=status<300)
def method_inventory(methods):
    from itertools import islice
    if isinstance(methods,(str,bytes)):raise ValueError("Expected method inventory")
    items=tuple(islice(methods,129))
    if len(items)>128:raise ValueError("Method inventory exceeds limit")
    return tuple(dict.fromkeys(normalize_method(m) for m in items))
def allow_header(methods):return ", ".join(method_inventory(methods))
def method_allowed(method,methods):return normalize_method(method) in method_inventory(methods)
def status_class(status):
    if type(status) is not int or not 100<=status<=599:raise ValueError("Invalid status")
    return status//100
def successful(status):return status_class(status)==2
def redirect_status(status):
    status_class(status)
    return status in (301,302,303,307,308)
def error_status(status):return status_class(status) in (4,5)

def with_implicit_head(methods):
    fields=method_inventory(methods)
    if "GET" not in fields or "HEAD" in fields:
        return fields
    return tuple(m for v in fields for m in ((v,"HEAD") if v=="GET" else (v,)))

def safe_methods(methods):
    return tuple(m for m in method_inventory(methods) if is_safe(m))

def idempotent_methods(methods):
    return tuple(m for m in method_inventory(methods) if is_idempotent(m))

def method_difference(left,right):
    a,b=method_inventory(left),set(method_inventory(right))
    return tuple(m for m in a if m not in b)

def method_intersection(left,right):
    a,b=method_inventory(left),set(method_inventory(right))
    return tuple(m for m in a if m in b)

def require_allowed_method(method,methods,*,implicit_head=False):
    if type(implicit_head) is not bool:
        raise ValueError("Invalid method policy")
    method=normalize_method(method)
    allowed=with_implicit_head(methods) if implicit_head else method_inventory(methods)
    if method not in allowed:
        raise ValueError("Method not allowed")
    return method

def method_policy_report(method,methods,*,implicit_head=False):
    if type(implicit_head) is not bool:
        raise ValueError("Invalid method policy")
    method=normalize_method(method)
    allowed=with_implicit_head(methods) if implicit_head else method_inventory(methods)
    return {"method":method,"allowed":method in allowed,"safe":is_safe(method),"idempotent":is_idempotent(method),"allow":allow_header(allowed)}

def redirect_method(method,status):
    method=normalize_method(method)
    if not redirect_status(status):
        raise ValueError("Expected redirect status")
    if (status==303 and method!="HEAD") or (status in (301,302) and method=="POST"):
        return "GET"
    return method

def response_body_required_empty(method,status,body):
    if not isinstance(body,bytes):
        raise TypeError("Expected body bytes")
    if not response_allows_body(method,status) and body:
        raise ValueError("Body forbidden for response")
    return body

def route_allow_header(methods,*,implicit_head=True,include_options=False):
    if type(implicit_head) is not bool or type(include_options) is not bool:
        raise ValueError("Invalid route policy")
    fields=with_implicit_head(methods) if implicit_head else method_inventory(methods)
    if include_options and "OPTIONS" not in fields:
        fields=(*fields,"OPTIONS")
    return allow_header(fields)
