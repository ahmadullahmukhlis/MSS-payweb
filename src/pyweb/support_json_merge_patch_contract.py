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
