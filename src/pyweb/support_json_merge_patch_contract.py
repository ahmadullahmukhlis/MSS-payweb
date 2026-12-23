from copy import deepcopy
from collections.abc import Mapping

def merge_patch(target,patch):
    if not isinstance(patch,Mapping): return deepcopy(patch)
    result=deepcopy(dict(target)) if isinstance(target,Mapping) else {}
    for key,value in patch.items():
        if value is None: result.pop(key,None)
        else: result[key]=merge_patch(result.get(key),value)
    return result


def patch_paths(patch,prefix=()):
    if not isinstance(patch,Mapping): return [prefix]
    return [p for key,value in patch.items() for p in (patch_paths(value,prefix+(key,)) if isinstance(value,Mapping) and value else [prefix+(key,)])]


def patch_removals(patch,prefix=()):
    if not isinstance(patch,Mapping): return []
    return [p for key,value in patch.items() for p in ([prefix+(key,)] if value is None else patch_removals(value,prefix+(key,)))]


def patch_is_noop(target,patch):
    return merge_patch(target,patch)==target


def patch_require_object(patch):
    if not isinstance(patch,Mapping): raise ValueError('Object patch required')
    return deepcopy(dict(patch))


def patch_depth(patch):
    return max((len(p) for p in patch_paths(patch)),default=0)


def patch_limit(patch,max_paths,max_depth):
    if len(patch_paths(patch))>max_paths or patch_depth(patch)>max_depth: raise ValueError('Patch budget exceeded')
    return deepcopy(patch)


def patch_apply_many(target,patches):
    result=deepcopy(target)
    for patch in patches: result=merge_patch(result,patch)
    return result


def patch_require_roots(patch,allowed):
    patch_require_object(patch)
    if set(patch)-set(allowed): raise ValueError('Unexpected patch roots')
    return deepcopy(patch)


def patch_require_no_removals(patch):
    if patch_removals(patch): raise ValueError('Deletion forbidden')
    return deepcopy(patch)


def patch_touches(patch,path):
    path=tuple(path)
    return any(p[:len(path)]==path or path[:len(p)]==p for p in patch_paths(patch))

def patch_require_paths(patch,allowed):
    allowed=tuple(tuple(p) for p in allowed)
    if any(not any(p[:len(a)]==a for a in allowed) for p in patch_paths(patch)):
        raise ValueError("Patch path not permitted")
    return deepcopy(patch)

def patch_forbid_paths(patch,forbidden):
    if any(patch_touches(patch,path) for path in forbidden):
        raise ValueError("Patch path prohibited")
    return deepcopy(patch)

def patch_changed_roots(target,patch):
    if not isinstance(target,Mapping) or not isinstance(patch,Mapping):
        raise TypeError("Expected objects")
    result=merge_patch(target,patch)
    return tuple(k for k in dict.fromkeys((*target,*result)) if (k in target)!=(k in result) or (k in target and k in result and (type(target[k]) is not type(result[k]) or target[k]!=result[k])))

def patch_preview(target,patch):
    result=merge_patch(target,patch)
    return {"before":deepcopy(target),"after":result,"paths":tuple(patch_paths(patch)),"removals":tuple(patch_removals(patch))}

def patch_if_version(target,patch,expected,*,field="version"):
    if not isinstance(target,Mapping) or type(expected) is not int or expected<0 or type(target.get(field)) is not int or target[field]!=expected:
        raise ValueError("Version conflict")
    patch_require_object(patch)
    patch_forbid_paths(patch,[(field,)])
    result=merge_patch(target,patch)
    result[field]=expected+1
    return result

def patch_validate_result(target,patch,validator):
    from .orm_tools import sync_call
    if not callable(validator):
        raise TypeError("Expected validator")
    result=merge_patch(target,patch)
    if sync_call(validator,deepcopy(result)) is not True:
        raise ValueError("Patch result rejected")
    return result

def patch_require_nonempty(patch):
    if not isinstance(patch,Mapping) or not patch:
        raise ValueError("Expected nonempty patch object")
    return deepcopy(patch)

def patch_apply_limited(target,patches,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid patch budget")
    selected=tuple(islice(patches,maximum+1))
    if len(selected)>maximum:
        raise ValueError("Too many patches")
    return patch_apply_many(target,selected)

def patch_require_preserved(target,patch,keys):
    if not isinstance(target,Mapping):
        raise TypeError("Expected target object")
    result=merge_patch(target,patch)
    if not isinstance(result,Mapping) or any(k not in target or k not in result or type(target[k]) is not type(result[k]) or target[k]!=result[k] for k in keys):
        raise ValueError("Protected field modified")
    return result
