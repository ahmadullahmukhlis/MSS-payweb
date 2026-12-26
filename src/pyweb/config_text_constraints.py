"""Explicit bounded text configuration policies."""
import unicodedata
from itertools import islice
def text_value(value,*,minimum=0,maximum=4096):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=65536: raise ValueError("Invalid length policy")
    if not isinstance(value,str) or not minimum<=len(value)<=maximum: raise ValueError("Invalid text length")
    if any(unicodedata.category(c) in ("Cc","Cs") for c in value): raise ValueError("Control or surrogate character")
    return value
def text_nonempty(v): return text_value(v,minimum=1)
def text_trim(v): return text_value(v).strip()
def text_nfc(v): return text_value(unicodedata.normalize("NFC",text_value(v)))
def text_ascii(v):
    v=text_value(v)
    if not v.isascii(): raise ValueError("ASCII required")
    return v
def text_byte_bounds(v,maximum):
    v=text_value(v)
    if type(maximum) is not int or not 0<=maximum<=65536 or len(v.encode("utf-8"))>maximum: raise ValueError("Byte budget exceeded")
    return v
def text_prefix(v,prefix):
    v,prefix=map(text_value,(v,prefix))
    if not v.startswith(prefix): raise ValueError("Missing prefix")
    return v
def text_suffix(v,suffix):
    v,suffix=map(text_value,(v,suffix))
    if not v.endswith(suffix): raise ValueError("Missing suffix")
    return v
def text_choice(v,choices):
    v=text_value(v); rows=tuple(islice(choices,1001))
    if len(rows)>1000 or v not in tuple(map(text_value,rows)): raise ValueError("Invalid choice")
    return v
def text_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:text_value(v) for k,v in values.items()}
