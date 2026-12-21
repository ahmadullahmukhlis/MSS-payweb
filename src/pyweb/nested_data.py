from collections.abc import Mapping
from copy import deepcopy
def _parts(path):
    if not isinstance(path,str) or not path or any(not x for x in path.split(".")):raise ValueError("Invalid path")
    return path.split(".")
def get_path(data,path,default=None):
    for key in _parts(path):
        if not isinstance(data,Mapping) or key not in data:return default
        data=data[key]
    return data
def has_path(data,path):
    marker=object()
    return get_path(data,path,marker) is not marker
def set_path(data,path,value):
    result=deepcopy(data);node=result;parts=_parts(path)
    for key in parts[:-1]:
        if key not in node:node[key]={}
        if not isinstance(node[key],dict):raise ValueError("Path crosses scalar")
        node=node[key]
    node[parts[-1]]=deepcopy(value)
    return result
def forget_path(data,path):
    result=deepcopy(data);node=result;parts=_parts(path)
    for key in parts[:-1]:
        if not isinstance(node,dict) or key not in node:return result
        node=node[key]
    if isinstance(node,dict):node.pop(parts[-1],None)
    return result
def pull_path(data,path,default=None):return get_path(data,path,default),forget_path(data,path)
def only_paths(data,paths):
    result={}
    for path in paths:
        if has_path(data,path):result=set_path(result,path,get_path(data,path))
    return result
def except_paths(data,paths):
    result=deepcopy(data)
    for path in paths:result=forget_path(result,path)
    return result
def flatten_paths(data,prefix=""):
    result={}
    for key,value in data.items():
        if not isinstance(key,str) or "." in key or not key:raise ValueError("Invalid key")
        path=prefix+"."+key if prefix else key
        if isinstance(value,Mapping) and value:result.update(flatten_paths(value,path))
        else:result[path]=deepcopy(value)
    return result
def expand_paths(data):
    result={}
    for key,value in data.items():
        if any(other.startswith(key+".") for other in data):raise ValueError("Conflicting paths")
        result=set_path(result,key,value)
    return result
def merge_deep(left,right):
    result=deepcopy(left)
    for key,value in right.items():
        result[key]=merge_deep(result[key],value) if isinstance(result.get(key),dict) and isinstance(value,Mapping) else deepcopy(value)
    return result
def default_path(data,path,value):return deepcopy(data) if has_path(data,path) else set_path(data,path,value)
def rename_path(data,old,new):
    if not has_path(data,old):return deepcopy(data)
    if has_path(data,new):raise ValueError("Destination exists")
    return set_path(forget_path(data,old),new,get_path(data,old))


def has_all_paths(data, paths):
    """Check every requested path, treating explicit null as present."""
    return all(has_path(data, path) for path in paths)


def has_any_paths(data, paths):
    return any(has_path(data, path) for path in paths)


def missing_paths(data, paths):
    """Return absent paths once, in request order."""
    return [path for path in dict.fromkeys(paths) if not has_path(data, path)]


def get_many_paths(data, paths, default=None):
    """Return a flat keyed selection without exposing mutable source values."""
    return {path: deepcopy(get_path(data, path, default)) for path in paths}


def set_many_paths(data, values):
    """Apply a mapping of dot paths atomically to a copy."""
    if not isinstance(values, Mapping):
        raise TypeError("Expected path mapping")
    result = deepcopy(data)
    for path, value in values.items():
        result = set_path(result, path, value)
    return result


def replace_path(data, path, value):
    """Replace an existing value only, including explicit null."""
    if not has_path(data, path):
        raise KeyError(path)
    return set_path(data, path, value)


def transform_path(data, path, callback):
    """Transform an existing value; the callback receives an independent copy."""
    if not callable(callback):
        raise TypeError("Expected callback")
    if not has_path(data, path):
        raise KeyError(path)
    return set_path(data, path, callback(deepcopy(get_path(data, path))))


def copy_path(data, source, destination):
    """Copy an existing path to a vacant destination without removing source."""
    if not has_path(data, source):
        raise KeyError(source)
    if has_path(data, destination):
        raise ValueError("Destination exists")
    return set_path(data, destination, get_path(data, source))


def swap_paths(data, first, second):
    """Swap two present, non-overlapping paths."""
    _parts(first)
    _parts(second)
    if not has_all_paths(data, (first, second)):
        raise KeyError("Swap path missing")
    if first == second:
        return deepcopy(data)
    if first.startswith(second + ".") or second.startswith(first + "."):
        raise ValueError("Overlapping paths")
    return set_many_paths(data, {first: get_path(data, second), second: get_path(data, first)})


def append_path(data, path, value):
    """Append to an existing list without mutating the input."""
    def append(items):
        if not isinstance(items, list):
            raise TypeError("Expected list")
        return items + [value]
    return transform_path(data, path, append)
