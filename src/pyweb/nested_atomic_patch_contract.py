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
