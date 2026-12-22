from collections.abc import Mapping
from copy import deepcopy

def _parts(path):
    parts=path.split('.') if isinstance(path,str) else tuple(path)
    if not parts or any(not isinstance(p,str) or not p for p in parts): raise ValueError('Invalid mapping path')
    return parts

def path_get(data,path,default=None):
    for key in _parts(path):
        if not isinstance(data,Mapping) or key not in data: return default
        data=data[key]
    return data


def path_exists(data,path):
    marker=object()
    return path_get(data,path,marker) is not marker


def path_set(data,path,value):
    result=deepcopy(dict(data))
    current=result
    parts=_parts(path)
    for key in parts[:-1]:
        child=current.setdefault(key,{})
        if not isinstance(child,dict): raise ValueError('Path crosses scalar')
        current=child
    current[parts[-1]]=deepcopy(value)
    return result


def path_remove(data,path):
    result=deepcopy(dict(data))
    current=result
    parts=_parts(path)
    for key in parts[:-1]:
        if not isinstance(current.get(key),dict): return result
        current=current[key]
    current.pop(parts[-1],None)
    return result


def path_default(data,path,value):
    return deepcopy(dict(data)) if path_exists(data,path) else path_set(data,path,value)


def path_update(data,path,callback):
    if not path_exists(data,path): raise KeyError(path)
    return path_set(data,path,callback(deepcopy(path_get(data,path))))


def path_select(data,paths):
    return {path:deepcopy(path_get(data,path)) for path in paths if path_exists(data,path)}


def path_reject(data,paths):
    result=deepcopy(dict(data))
    for path in paths: result=path_remove(result,path)
    return result


def path_rename(data,source,target):
    if not path_exists(data,source): raise KeyError(source)
    if _parts(source)==_parts(target): return deepcopy(dict(data))
    if path_exists(data,target): raise ValueError('Target exists')
    return path_set(path_remove(data,source),target,path_get(data,source))


def path_require(data,path):
    if not path_exists(data,path): raise KeyError(path)
    return path_get(data,path)
