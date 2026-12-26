"""Canonical UUID configuration and explicit version restrictions."""
from uuid import UUID
import re
_PATTERN=re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
def uuid_value(value):
    if isinstance(value,UUID): return value
    if not isinstance(value,str) or not _PATTERN.fullmatch(value): raise ValueError("Invalid UUID")
    return UUID(value)
def uuid_format(value): return str(uuid_value(value))
def uuid_bytes(value): return uuid_value(value).bytes
def uuid_from_bytes(value):
    if not isinstance(value,bytes) or len(value)!=16: raise ValueError("Expected 16 bytes")
    return UUID(bytes=value)
def uuid_integer(value): return uuid_value(value).int
def uuid_from_integer(value):
    if type(value) is not int or not 0<=value<2**128: raise ValueError("Invalid UUID integer")
    return UUID(int=value)
def uuid_version(value): return uuid_value(value).version
def uuid_require_version(value,version):
    if type(version) is not int or not 1<=version<=8: raise ValueError("Invalid version")
    result=uuid_value(value)
    if result.version!=version: raise ValueError("UUID version mismatch")
    return result
def uuid_nonzero(value):
    result=uuid_value(value)
    if not result.int: raise ValueError("Nil UUID forbidden")
    return result
def uuid_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:uuid_value(v) for k,v in values.items()}
