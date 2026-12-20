import re

def object_key(value, *, maximum=1024):
    if type(maximum) is not int or maximum<1 or not isinstance(value,str) or not value or len(value.encode("utf-8"))>maximum:
        raise ValueError("Invalid object key")
    parts=value.split("/")
    if any(p in ("",".","..") or not re.fullmatch(r"[A-Za-z0-9_.-]+",p) for p in parts):
        raise ValueError("Invalid object key segment")
    return value

def join_key(*parts):
    return object_key("/".join(object_key(p) for p in parts))
