"""Apply explicit set/remove/test operations to copies of nested mappings."""
from copy import deepcopy
from itertools import islice
from .nested_data import get_path, has_path, set_path, forget_path

def apply_patch(data, operations, *, allowed, maximum=100):
    if not isinstance(data,dict):
        raise TypeError("Expected mapping")
    if type(maximum) is not int or not 1 <= maximum <= 1000:
        raise ValueError("Invalid patch limit")
    permitted = frozenset(allowed)
    if len(permitted)>1000 or any(not isinstance(p,str) or not p or len(p)>512 or len(p.split("."))>16 or any(not part for part in p.split(".")) for p in permitted):
        raise ValueError("Invalid allowed path")
    rows=list(islice(operations,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Patch operation limit exceeded")
    result=deepcopy(data)
    for op in rows:
        if not isinstance(op,dict) or type(op.get("path")) is not str or op["path"] not in permitted:
            raise ValueError("Unexpected patch path")
        action,path=op.get("op"),op["path"]
        if action in ("set","test") and set(op)=={"op","path","value"}:
            if action=="set":
                result=set_path(result,path,op["value"])
            elif not has_path(result,path) or get_path(result,path)!=op["value"]:
                raise ValueError("Patch test failed")
        elif action=="remove" and set(op)=={"op","path"}:
            if not has_path(result,path):
                raise ValueError("Missing removal path")
            result=forget_path(result,path)
        else:
            raise ValueError("Unexpected patch operation")
    return result

def patch_set(path,value):
    return {'op':'set','path':path,'value':deepcopy(value)}

def patch_remove(path):
    return {'op':'remove','path':path}

def patch_test(path,value):
    return {'op':'test','path':path,'value':deepcopy(value)}

def patch_paths(operations,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid limit')
    rows=tuple(islice(operations,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many operations')
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('path'),str) or not row['path']: raise ValueError('Invalid patch')
    return tuple(dict.fromkeys(row['path'] for row in rows))

def patch_preview(data,operations,*,allowed,maximum=100):
    rows=tuple(islice(operations,maximum+1)) if type(maximum) is int and 1<=maximum<=1000 else ()
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid limit')
    result=apply_patch(data,rows,allowed=allowed,maximum=maximum)
    changes={}
    for path in patch_paths(rows,maximum=maximum):
        before,after=has_path(data,path),has_path(result,path)
        old=get_path(data,path) if before else None; new=get_path(result,path) if after else None
        if before!=after or old!=new: changes[path]={'before_present':before,'after_present':after,'before':deepcopy(old),'after':deepcopy(new)}
    return {'result':result,'changes':changes}

def patch_changed_paths(data,operations,*,allowed):
    return tuple(patch_preview(data,operations,allowed=allowed)['changes'])

def patch_digest(operations,*,maximum=100):
    from .json_serialization import json_digest
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid limit')
    rows=tuple(islice(operations,maximum+1)); patch_paths(rows,maximum=maximum)
    return json_digest(rows)

def patch_confirmed(data,operations,*,allowed,expected):
    import hmac
    rows=tuple(islice(operations,101))
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(patch_digest(rows),expected): raise ValueError('Patch digest mismatch')
    return apply_patch(data,rows,allowed=allowed)

def patch_authorized(data,operations,*,allowed,actor,authorize):
    from .orm_tools import sync_call
    rows=tuple(islice(operations,101)); paths=patch_paths(rows)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,path) is not True for path in paths): raise PermissionError('Patch denied')
    return apply_patch(data,rows,allowed=allowed)

def patch_compose(*batches,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid limit')
    rows=[]
    for batch in batches:
        rows.extend(islice(batch,maximum-len(rows)+1))
        if len(rows)>maximum: raise ValueError('Too many operations')
    patch_paths(rows,maximum=maximum)
    return tuple(deepcopy(rows))
