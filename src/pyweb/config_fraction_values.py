"""Exact fraction settings with bounded inputs."""
from fractions import Fraction
import re

def fraction_value(value):
    if type(value) is int and abs(value)<=10**12: return Fraction(value)
    if isinstance(value,str) and re.fullmatch(r"-?[0-9]{1,12}(?:/[0-9]{1,12})?",value):
        try: return Fraction(value)
        except ZeroDivisionError: pass
    raise ValueError("Invalid fraction")
def fraction_bounds(value,minimum,maximum):
    n,a,b=map(fraction_value,(value,minimum,maximum))
    if not a<=n<=b: raise ValueError("Outside bounds")
    return n
def fraction_format(value):
    n=fraction_value(value)
    return f"{n.numerator}/{n.denominator}"
def fraction_add(a,b): return fraction_value(a)+fraction_value(b)
def fraction_subtract(a,b): return fraction_value(a)-fraction_value(b)
def fraction_multiply(a,b): return fraction_value(a)*fraction_value(b)
def fraction_divide(a,b):
    x,y=map(fraction_value,(a,b))
    if not y: raise ValueError("Zero divisor")
    return x/y
def fraction_floor(value):
    n=fraction_value(value)
    return n.numerator//n.denominator
def fraction_ceil(value):
    n=fraction_value(value)
    return -(-n.numerator//n.denominator)
def fraction_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:fraction_value(v) for k,v in values.items()}
