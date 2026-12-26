"""Explicit boolean settings and tri-state override resolution."""
from itertools import islice

def boolean_value(value):
    if type(value) is bool: return value
    if isinstance(value,str) and len(value)<=8:
        normalized=value.lower()
        if normalized in ("true","yes","on","1"): return True
        if normalized in ("false","no","off","0"): return False
    raise ValueError("Invalid boolean configuration")

def optional_boolean(value):
    return None if value is None else boolean_value(value)

def boolean_override(base,override):
    default=boolean_value(base)
    return default if override is None else boolean_value(override)

def boolean_layers(default,layers):
    result=boolean_value(default)
    rows=tuple(islice(layers,101))
    if len(rows)>100: raise ValueError("Too many layers")
    for value in rows: result=boolean_override(result,value)
    return result

def boolean_fields(values,defaults):
    if not isinstance(values,dict) or not isinstance(defaults,dict) or len(defaults)>1000 or not values.keys()<=defaults.keys(): raise ValueError("Invalid fields")
    return {key:boolean_override(value,values.get(key)) for key,value in defaults.items()}

def require_enabled(value):
    if not boolean_value(value): raise ValueError("Setting must be enabled")
    return True

def require_disabled(value):
    if boolean_value(value): raise ValueError("Setting must be disabled")
    return False

def boolean_changes(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys() or len(before)>1000: raise ValueError("Mismatched settings")
    return {k:(a,b) for k in before if (a:=boolean_value(before[k]))!=(b:=boolean_value(after[k]))}

def format_boolean(value):
    return "true" if boolean_value(value) else "false"

def boolean_inventory(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    result={"enabled":[],"disabled":[]}
    for key,value in values.items(): result["enabled" if boolean_value(value) else "disabled"].append(key)
    return {key:tuple(rows) for key,rows in result.items()}
