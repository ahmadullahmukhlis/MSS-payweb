from collections.abc import Mapping

def resolve_method(method: str, headers: Mapping[str,str], *, enabled=False):
    """Resolve a trusted application's POST override; authorization must use the result."""
    if not isinstance(method,str) or method not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"):
        raise ValueError("Invalid method")
    if not enabled or method!="POST":
        return method
    values=[value for key,value in headers.items() if key.lower()=="x-http-method-override"]
    if not values:
        return method
    if len(values)!=1 or values[0] not in ("PUT","PATCH","DELETE"):
        raise ValueError("Invalid method override")
    return values[0]
