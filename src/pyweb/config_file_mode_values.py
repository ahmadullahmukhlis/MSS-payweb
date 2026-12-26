"""Portable permission-bit settings, excluding special mode bits."""
import re
def mode_value(value):
    if type(value) is int and 0<=value<=0o777: return value
    if isinstance(value,str) and re.fullmatch(r"(?:0o)?[0-7]{3}",value): return int(value,8)
    raise ValueError("Invalid permission mode")
def mode_format(value): return format(mode_value(value),"03o")
def mode_owner(value): return (mode_value(value)>>6)&7
def mode_group(value): return (mode_value(value)>>3)&7
def mode_other(value): return mode_value(value)&7
def mode_compose(owner,group,other):
    if any(type(v) is not int or not 0<=v<=7 for v in (owner,group,other)): raise ValueError("Invalid permission bits")
    return (owner<<6)|(group<<3)|other
def mode_mask(value,mask): return mode_value(value)&~mode_value(mask)
def mode_allows(value,required):
    a,b=map(mode_value,(value,required))
    return a&b==b
def mode_require_max(value,maximum):
    a,b=map(mode_value,(value,maximum))
    if a&~b: raise ValueError("Excessive permission bits")
    return a
def mode_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:mode_value(v) for k,v in values.items()}
