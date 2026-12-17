from fastapi import Request,HTTPException

def require_methods(*methods):
    allowed=tuple(sorted(set(methods)))
    if not allowed or any(m not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"} for m in allowed):raise ValueError("Invalid HTTP methods")
    async def dependency(request:Request):
        if request.method not in allowed:raise HTTPException(405,"Method not allowed",headers={"Allow":", ".join(allowed)})
        return request.method
    return dependency

def normalize_methods(methods):
    if not isinstance(methods,(tuple,list,set,frozenset)) or not methods or any(not isinstance(m,str) or m not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"} for m in methods):raise ValueError("Invalid HTTP methods")
    return tuple(sorted(set(methods)))

def allow_value(methods):
    return ", ".join(normalize_methods(methods))

def method_allowed(method,methods):
    return method in normalize_methods(methods)

def with_head(methods):
    allowed=set(normalize_methods(methods))
    if "GET" in allowed:allowed.add("HEAD")
    return tuple(sorted(allowed))

def intersect_methods(left,right):
    return tuple(sorted(set(normalize_methods(left))&set(normalize_methods(right))))

def method_report(method,methods):
    allowed=normalize_methods(methods)
    return {"method":method,"allowed":method in allowed,"allow":", ".join(allowed)}

def require_safe_methods():
    return require_methods("GET","HEAD","OPTIONS")

def require_with_head(*methods):
    return require_methods(*with_head(methods))

def require_intersection(left,right):
    return require_methods(*intersect_methods(left,right))

def method_policy(methods,*,allow_head=False):
    if type(allow_head) is not bool:raise ValueError("Invalid policy")
    allowed=with_head(methods) if allow_head else normalize_methods(methods)
    return {"methods":allowed,"allow":allow_value(allowed),"dependency":require_methods(*allowed)}

