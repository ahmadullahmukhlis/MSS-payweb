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


def path_set_many(data, values):
    if not isinstance(values, Mapping) or len(values)>1000:
        raise ValueError("Invalid path mapping")
    result=deepcopy(dict(data))
    for path,value in values.items():
        result=path_set(result,path,value)
    return result

def path_require_many(data, paths):
    selected=tuple(paths)
    if len(selected)>1000:
        raise ValueError("Too many paths")
    return {path:deepcopy(path_require(data,path)) for path in selected}

def path_copy(data, source, target, *, overwrite=False):
    if type(overwrite) is not bool:
        raise TypeError("Expected boolean overwrite policy")
    if not overwrite and path_exists(data,target):
        raise ValueError("Target exists")
    return path_set(data,target,path_require(data,source))

def path_compare_and_set(data,path,expected,value):
    if not path_exists(data,path):
        return None
    current=path_get(data,path)
    if type(current) is not type(expected) or current!=expected:
        return None
    return path_set(data,path,value)

def path_pop(data,path):
    value=deepcopy(path_require(data,path))
    return value,path_remove(data,path)

def path_append(data,path,value,*,maximum=1000):
    items=path_require(data,path)
    if type(maximum) is not int or not 1<=maximum<=100000 or not isinstance(items,list) or len(items)>=maximum:
        raise ValueError("Invalid list or capacity")
    return path_set(data,path,[*items,value])

def path_increment(data,path,amount=1):
    current=path_require(data,path)
    if type(current) is not int or type(amount) is not int:
        raise TypeError("Expected integer")
    return path_set(data,path,current+amount)

def path_toggle(data,path):
    current=path_require(data,path)
    if type(current) is not bool:
        raise TypeError("Expected boolean")
    return path_set(data,path,not current)

def path_merge(data,path,values):
    current=path_require(data,path)
    if not isinstance(current,Mapping) or not isinstance(values,Mapping):
        raise TypeError("Expected mappings")
    return path_set(data,path,{**current,**values})

def path_missing(data,paths):
    return tuple(path for path in dict.fromkeys(paths) if not path_exists(data,path))
