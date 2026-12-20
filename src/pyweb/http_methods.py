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
