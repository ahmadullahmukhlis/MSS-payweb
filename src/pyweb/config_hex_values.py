"""Bounded hexadecimal binary configuration without implicit coercion."""
import re
def hex_value(value):
    if not isinstance(value,str) or len(value)>8192 or len(value)%2 or not re.fullmatch(r"[0-9a-fA-F]*",value): raise ValueError("Invalid hex")
    return bytes.fromhex(value)
def hex_format(value):
    if not isinstance(value,bytes) or len(value)>4096: raise ValueError("Invalid bytes")
    return value.hex()
def hex_length(value): return len(hex_value(value))
def hex_bounds(value,minimum,maximum):
    data=hex_value(value)
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=len(data)<=maximum<=4096: raise ValueError("Invalid length")
    return data
def hex_normalize(value): return hex_format(hex_value(value))
def hex_concat(left,right): return hex_format(hex_value(left)+hex_value(right))
def hex_slice(value,start,stop):
    data=hex_value(value)
    if type(start) is not int or type(stop) is not int or not 0<=start<=stop<=len(data): raise ValueError("Invalid slice")
    return hex_format(data[start:stop])
def hex_equal(left,right):
    from hmac import compare_digest
    return compare_digest(hex_value(left),hex_value(right))
def hex_xor(left,right):
    a,b=map(hex_value,(left,right))
    if len(a)!=len(b): raise ValueError("Length mismatch")
    return hex_format(bytes(x^y for x,y in zip(a,b)))
def hex_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:hex_value(v) for k,v in values.items()}
