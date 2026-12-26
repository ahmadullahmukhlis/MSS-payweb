"""Bounded integer configuration with exact step validation."""
import re
from itertools import islice
MAX=2**63-1

def integer_value(value):
    if isinstance(value,str) and re.fullmatch(r"-?[0-9]{1,19}",value):
        value=int(value)
    if type(value) is not int or not -MAX-1<=value<=MAX:
        raise ValueError("Invalid integer")
    return value

def integer_bounds(value,minimum,maximum):
    n,lo,hi=map(integer_value,(value,minimum,maximum))
    if not lo<=n<=hi: raise ValueError("Integer outside bounds")
    return n

def integer_step(value,step,*,origin=0):
    n,s,o=map(integer_value,(value,step,origin))
    if s<=0 or (n-o)%s: raise ValueError("Integer outside step grid")
    return n

def integer_clamp(value,minimum,maximum):
    n,lo,hi=map(integer_value,(value,minimum,maximum))
    if lo>hi: raise ValueError("Reversed bounds")
    return min(hi,max(lo,n))

def integer_floor(value,step,*,origin=0):
    n,s,o=map(integer_value,(value,step,origin))
    if s<=0: raise ValueError("Invalid step")
    return integer_value(o+(n-o)//s*s)

def integer_ceil(value,step,*,origin=0):
    n,s,o=map(integer_value,(value,step,origin))
    if s<=0: raise ValueError("Invalid step")
    return integer_value(o-(-(n-o)//s)*s)

def integer_choices(value,choices):
    n=integer_value(value); rows=tuple(islice(choices,1001))
    if len(rows)>1000 or n not in tuple(map(integer_value,rows)):
        raise ValueError("Invalid integer choice")
    return n

def integer_fields(values,defaults):
    if not isinstance(values,dict) or not isinstance(defaults,dict) or len(defaults)>1000 or not values.keys()<=defaults.keys():
        raise ValueError("Invalid settings")
    return {k:integer_value(values.get(k,v)) for k,v in defaults.items()}

def integer_product(left,right):
    return integer_value(integer_value(left)*integer_value(right))

def integer_grid_count(minimum,maximum,step):
    lo,hi,s=map(integer_value,(minimum,maximum,step))
    if lo>hi or s<=0: raise ValueError("Invalid grid")
    return (hi-lo)//s+1
