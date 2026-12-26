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

def object_key_inventory(keys,*,maximum=1000):
    from itertools import islice
    if isinstance(keys,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid inventory')
    rows=tuple(object_key(k) for k in islice(keys,maximum+1))
    if len(rows)>maximum or len(set(rows))!=len(rows):raise ValueError('Invalid inventory')
    return rows

def object_prefix_groups(keys,*,maximum=1000):
    result={}
    for key in object_key_inventory(keys,maximum=maximum):result.setdefault(object_segments(key)[0],[]).append(key)
    return {k:tuple(v) for k,v in result.items()}

def object_select_prefix(keys,prefix,*,maximum=1000):
    object_key(prefix)
    return tuple(k for k in object_key_inventory(keys,maximum=maximum) if object_within(k,prefix))

def object_inventory_diff(before,after,*,maximum=1000):
    a,b=set(object_key_inventory(before,maximum=maximum)),set(object_key_inventory(after,maximum=maximum))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def object_move_plan(keys,source,destination,*,maximum=1000):
    rows=object_scoped_inventory(source,keys,maximum=maximum);object_key(destination)
    if source==destination or object_within(destination,source):raise ValueError('Overlapping destination')
    return {key:object_namespace(destination,relative) for relative,key in rows.items()}

def object_move_conflicts(plan,existing):
    from collections.abc import Mapping
    if not isinstance(plan,Mapping):raise ValueError('Invalid move plan')
    targets=object_key_inventory(plan.values());known=set(object_key_inventory(existing))
    return tuple(t for t in targets if t in known)

def object_authorized_batch(prefix,relatives,*,actor,authorize,action):
    rows=object_key_inventory(relatives)
    return tuple(object_authorized_key(prefix,k,actor=actor,authorize=authorize,action=action) for k in rows)

def object_batch_execute(prefix,relatives,operation,*,actor,authorize,action):
    from .orm_tools import sync_call
    if not callable(operation):raise TypeError('Operation required')
    keys=object_authorized_batch(prefix,relatives,actor=actor,authorize=authorize,action=action)
    return {k:sync_call(operation,k) for k in keys}

def object_move_authorized(keys,source,destination,*,actor,authorize,existing=()):
    from .orm_tools import sync_call
    plan=object_move_plan(keys,source,destination)
    if object_move_conflicts(plan,existing):raise ValueError('Destination exists')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,a,k) is not True for old,new in plan.items() for a,k in (('read',old),('delete',old),('write',new))):raise PermissionError('Move denied')
    return plan

def object_plan_digest(plan):
    import hashlib,json
    from collections.abc import Mapping
    if not isinstance(plan,Mapping):raise ValueError('Invalid move plan')
    object_key_inventory(plan);object_key_inventory(plan.values())
    return hashlib.sha256(json.dumps(dict(plan),sort_keys=True,separators=(',',':')).encode()).hexdigest()


async def async_object_batch_execute(prefix,relatives,operation,*,actor,authorize,action):
    """Authorize every scoped object before invoking any storage operation."""
    from inspect import isawaitable
    if action not in ("read","write","delete","list"):
        raise ValueError("Invalid action")
    if actor is None or not callable(authorize):
        raise PermissionError("Object access denied")
    if not callable(operation):
        raise TypeError("Operation required")
    object_key(prefix)
    keys=tuple(object_namespace(prefix,key) for key in object_key_inventory(relatives))
    for key in keys:
        decision=authorize(actor,action,key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Object access denied")
    result={}
    for key in keys:
        value=operation(key)
        result[key]=await value if isawaitable(value) else value
    return result
