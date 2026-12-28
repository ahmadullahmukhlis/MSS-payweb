from fastapi import Request,HTTPException

def required_header(name,*,max_length=256,validate=None):
    if not isinstance(name,str) or not name.isascii() or not name or any(not(c.isalnum() or c=="-") for c in name):raise ValueError("Invalid header name")
    if type(max_length) is not int or not 1<=max_length<=8192:raise ValueError("Invalid limit")
    async def dependency(request:Request):
        values=request.headers.getlist(name)
        if len(values)!=1:raise HTTPException(400,"Missing or duplicate required header")
        value=values[0]
        if not value or len(value)>max_length or any(ord(c)<32 for c in value):raise HTTPException(400,"Invalid header")
        if validate is not None and validate(value) is not True:raise HTTPException(400,"Invalid header")
        return value
    return dependency

def optional_header(name,*,max_length=256,validate=None):
    required=required_header(name,max_length=max_length,validate=validate)
    async def dependency(request:Request):
        if not request.headers.getlist(name):return None
        return await required(request)
    return dependency

def integer_header(name,*,minimum=0,maximum=2147483647):
    import re
    read=required_header(name,max_length=13,validate=lambda v:bool(re.fullmatch(r"-?[0-9]{1,12}",v)) and minimum<=int(v)<=maximum)
    async def dependency(request:Request):return int(await read(request))
    return dependency

def boolean_header(name):
    read=required_header(name,validate=lambda v:v in ("true","false","1","0"))
    async def dependency(request:Request):return (await read(request)) in ("true","1")
    return dependency

def choice_header(name,choices):
    choices=frozenset(choices)
    if not choices:raise ValueError("Expected choices")
    return required_header(name,validate=lambda v:v in choices)

def uuid_header(name):
    from uuid import UUID
    def valid(value):
        try:return str(UUID(value))==value.lower()
        except ValueError:return False
    read=required_header(name,max_length=36,validate=valid)
    async def dependency(request:Request):return UUID(await read(request))
    return dependency

def token_header(name,*,max_length=256):
    import re
    return required_header(name,max_length=max_length,validate=lambda v:bool(re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+",v)))

def csv_header(name,*,maximum=32):
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid limit")
    read=required_header(name,max_length=8192)
    async def dependency(request:Request):
        items=tuple(v.strip() for v in (await read(request)).split(","))
        if len(items)>maximum or any(not v for v in items):raise HTTPException(400,"Invalid header list")
        return items
    return dependency

def json_object_header(name,*,max_length=1024):
    from .validation_catalog import _strict_json
    read=required_header(name,max_length=max_length)
    async def dependency(request:Request):
        try:
            value=_strict_json(await read(request))
            if not isinstance(value,dict):raise ValueError
            return value
        except (ValueError,RecursionError):raise HTTPException(400,"Invalid header object") from None
    return dependency

def sha256_header(name):
    import re
    return required_header(name,max_length=64,validate=lambda v:bool(re.fullmatch(r"[0-9a-f]{64}",v)))

def bounded_ascii_header(name,*,max_length=256):
    return required_header(name,max_length=max_length,validate=lambda v:v.isascii() and all(32<=ord(c)<=126 for c in v))

def optional_integer_header(name,*,minimum=0,maximum=2147483647):
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum:raise ValueError("Invalid bounds")
    read=integer_header(name,minimum=minimum,maximum=maximum)
    async def dependency(request:Request):
        return None if not request.headers.getlist(name) else await read(request)
    return dependency

def optional_boolean_header(name):
    read=boolean_header(name)
    async def dependency(request:Request):
        return None if not request.headers.getlist(name) else await read(request)
    return dependency

def enum_header(name,enum):
    from enum import Enum
    if not isinstance(enum,type) or not issubclass(enum,Enum) or any(not isinstance(v.value,str) for v in enum):raise TypeError("Expected string enum")
    read=choice_header(name,[v.value for v in enum])
    async def dependency(request:Request):return enum(await read(request))
    return dependency

def decimal_header(name,*,minimum=None,maximum=None):
    from decimal import Decimal
    import re
    lower=None if minimum is None else Decimal(str(minimum))
    upper=None if maximum is None else Decimal(str(maximum))
    if any(v is not None and not v.is_finite() for v in (lower,upper)) or lower is not None and upper is not None and lower>upper:raise ValueError("Invalid bounds")
    def valid(value):
        if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?",value):return False
        number=Decimal(value)
        return (lower is None or number>=lower) and (upper is None or number<=upper)
    read=required_header(name,max_length=32,validate=valid)
    async def dependency(request:Request):return Decimal(await read(request))
    return dependency

def unique_csv_header(name,*,maximum=32):
    read=csv_header(name,maximum=maximum)
    async def dependency(request:Request):
        rows=await read(request)
        if len(set(rows))!=len(rows):raise HTTPException(400,"Duplicate header items")
        return rows
    return dependency
