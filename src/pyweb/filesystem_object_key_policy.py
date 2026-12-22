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

def object_segments(value):
    return tuple(object_key(value).split("/"))

def object_parent(value):
    parts=object_segments(value)
    return "/".join(parts[:-1]) if len(parts)>1 else None

def object_basename(value):
    return object_segments(value)[-1]

def object_within(value,prefix):
    parts,base=object_segments(value),object_segments(prefix)
    return len(parts)>len(base) and parts[:len(base)]==base

def object_relative(value,prefix):
    if not object_within(value,prefix):raise ValueError("Object outside namespace")
    return "/".join(object_segments(value)[len(object_segments(prefix)):])

def object_namespace(prefix,relative):
    return join_key(prefix,relative)

def object_scoped_inventory(prefix,keys,*,maximum=1000):
    from itertools import islice
    object_key(prefix)
    if isinstance(keys,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid object inventory")
    rows=tuple(islice(keys,maximum+1))
    if len(rows)>maximum:raise ValueError("Inventory exceeds budget")
    result={}
    for key in rows:
        relative=object_relative(key,prefix)
        if relative in result:raise ValueError("Duplicate object")
        result[relative]=key
    return result

def object_authorized_key(prefix,relative,*,actor,authorize,action):
    from .orm_tools import sync_call
    if action not in ("read","write","delete","list"):raise ValueError("Invalid action")
    key=object_namespace(prefix,relative)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,action,key) is not True:raise PermissionError("Object access denied")
    return key

def object_scoped_operation(prefix,relative,operation,*,actor,authorize,action):
    from .orm_tools import sync_call
    key=object_authorized_key(prefix,relative,actor=actor,authorize=authorize,action=action)
    return sync_call(operation,key)

def object_prefix_move(value,source,destination):
    return object_namespace(destination,object_relative(value,source))
