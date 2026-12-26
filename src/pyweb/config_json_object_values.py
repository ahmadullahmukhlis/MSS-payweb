"""Strict JSON object settings with duplicate-key and resource checks."""
import json
from itertools import islice

def _pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("Duplicate JSON key")
        result[k]=v
    return result

def _constant(value):
    raise ValueError("Nonfinite JSON number")

def json_object(value):
    if not isinstance(value,str) or len(value)>65536: raise ValueError("Invalid JSON setting")
    try:
        result=json.loads(value,object_pairs_hook=_pairs,parse_constant=_constant)
    except (ValueError,RecursionError) as exc:
        raise ValueError("Invalid JSON object setting") from exc
    if not isinstance(result,dict): raise ValueError("Object required")
    _validate(result)
    return result

def _validate(value):
    import math
    pending=[(value,0)]; count=0
    while pending:
        item,depth=pending.pop();count+=1
        if count>10000 or depth>32: raise ValueError("JSON complexity exceeded")
        if isinstance(item,dict):
            if any(not isinstance(k,str) for k in item): raise ValueError("Invalid key")
            pending.extend((v,depth+1) for v in item.values())
        elif isinstance(item,list): pending.extend((v,depth+1) for v in item)
        elif type(item) is float:
            if not math.isfinite(item): raise ValueError("Nonfinite number")
        elif item is not None and type(item) not in (str,int,bool):
            raise ValueError("Invalid JSON value")

def json_object_format(value):
    if not isinstance(value,dict): raise ValueError("Object required")
    _validate(value)
    result=json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)
    if len(result)>65536: raise ValueError("JSON size exceeded")
    return result

def json_object_normalize(value): return json_object_format(json_object(value))
def json_object_keys(value): return tuple(json_object(value))
def json_object_require(value,required):
    result=json_object(value); keys=tuple(islice(required,1001))
    if len(keys)>1000 or any(k not in result for k in keys): raise ValueError("Required key missing")
    return result
def json_object_select(value,keys):
    result=json_object(value); selected=tuple(islice(keys,1001))
    if len(selected)>1000: raise ValueError("Key limit exceeded")
    return {k:result[k] for k in selected if k in result}
def json_object_merge(defaults,overrides):
    result=json_object(defaults);result.update(json_object(overrides))
    return json_object_format(result)
def json_object_unknown(value,allowed):
    keys=tuple(islice(allowed,1001))
    if len(keys)>1000: raise ValueError("Key limit exceeded")
    known=set(keys)
    return tuple(k for k in json_object(value) if k not in known)
def json_object_equal(left,right): return json_object_normalize(left)==json_object_normalize(right)
def json_object_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    return {k:json_object(v) for k,v in values.items()}
