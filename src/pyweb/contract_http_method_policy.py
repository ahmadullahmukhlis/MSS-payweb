import re
def method_name(method):
    if not isinstance(method,str) or not re.fullmatch(r"[!#$%&'*+.^_|~0-9A-Za-z-]{1,64}",method):
        raise ValueError("Invalid method")
    return method

def is_safe(method):
    return method_name(method) in ("GET","HEAD","OPTIONS","TRACE")

def is_idempotent(method):
    return is_safe(method) or method in ("PUT","DELETE")

def method_allows_response_body(method,status):
    if type(status) is not int or not 100<=status<=599:
        raise ValueError("Invalid status")
    return method_name(method)!="HEAD" and not (100<=status<200 or status in (204,205,304) or method=="CONNECT" and 200<=status<300)

def allow_header(methods):
    return ", ".join(sorted(set(map(method_name,methods))))
