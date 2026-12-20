def validate_cookie_prefix(name, *, secure=False, path=None, domain=None):
    if not isinstance(name,str) or not name or any(ord(c)<33 or ord(c)>126 or c in '()<>@,;:"/[]?={}\\' for c in name):
        raise ValueError("Invalid cookie name")
    if name.startswith("__Secure-") and not secure:
        raise ValueError("Secure flag required")
    if name.startswith("__Host-") and (not secure or path!="/" or domain is not None):
        raise ValueError("Host cookie requires Secure, root path and no Domain")
    return name
