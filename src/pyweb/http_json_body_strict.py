import json
from fastapi import Request,HTTPException

async def strict_json(request:Request,*,max_bytes=65536,max_messages=10000,timeout=10):
    """Compatibility entry point for the shared strict request admission path."""
    return await strict_json_value(request,max_bytes=max_bytes,
                                   max_messages=max_messages,timeout=timeout)

def validate_json_limit(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid JSON byte budget')
    return max_bytes

def decode_strict_json(body,*,max_bytes=65536):
    from math import isfinite
    validate_json_limit(max_bytes)
    if not isinstance(body,bytes) or len(body)>max_bytes: raise ValueError('Invalid JSON body')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate JSON field')
            result[k]=v
        return result
    def invalid(value): raise ValueError('Invalid number')
    def number(value):
        result=float(value)
        if not isfinite(result): raise ValueError('Non-finite number')
        return result
    try: return json.loads(body.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid,parse_float=number)
    except (ValueError,UnicodeError,RecursionError) as exc: raise ValueError('Invalid JSON') from exc

def json_content_type(request,*,allow_suffix=False):
    from .http_media_type_validation import content_type_from_headers,require_utf8,is_json
    if type(allow_suffix) is not bool: raise ValueError('Invalid suffix policy')
    try:
        raw=content_type_from_headers(request.headers.getlist('content-type'));kind=require_utf8(raw)
        if kind!='application/json' and not (allow_suffix and is_json(kind)): raise ValueError('Unsupported media')
        return kind
    except ValueError: raise HTTPException(415,'Unsupported JSON media') from None

async def read_json_bytes(request,*,max_bytes=65536,allow_suffix=False,
                          max_messages=10000,timeout=10):
    import asyncio
    import math
    from .http_request_size_limit import read_checked_body,validate_message_budget
    validate_json_limit(max_bytes)
    validate_message_budget(max_messages)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
        raise ValueError("Invalid JSON intake deadline")
    json_content_type(request,allow_suffix=allow_suffix)
    encodings=request.headers.getlist("content-encoding")
    private={"Cache-Control":"no-store"}
    if encodings and [v.strip().lower() for v in encodings]!=["identity"]:
        raise HTTPException(415,"Unsupported JSON encoding",headers=private)
    try:
        async with asyncio.timeout(timeout):
            cached=getattr(request,"_body",None)
            if cached is not None:
                async def receive_cached():
                    return {"type":"http.request","body":cached,"more_body":False}
                receive=receive_cached
            elif getattr(request,"_stream_consumed",False):
                raise ValueError("Request stream already consumed")
            else:
                receive=request.receive
            body=await read_checked_body(request.scope,receive,
                                         max_bytes=max_bytes,max_messages=max_messages)
        if body is None:
            raise ValueError("Disconnected")
        return body
    except TimeoutError:
        raise HTTPException(408,"JSON intake timed out",headers=private) from None
    except OverflowError:
        raise HTTPException(413,"JSON body too large",headers=private) from None
    except ValueError:
        raise HTTPException(400,"Invalid JSON body framing",headers=private) from None

async def strict_json_value(request,*,max_bytes=65536,allow_suffix=False,
                            max_messages=10000,timeout=10):
    body=await read_json_bytes(request,max_bytes=max_bytes,allow_suffix=allow_suffix,
                               max_messages=max_messages,timeout=timeout)
    try:return decode_strict_json(body,max_bytes=max_bytes)
    except ValueError:raise HTTPException(400,"Invalid JSON",headers={"Cache-Control":"no-store"}) from None

async def strict_json_object(request,**options):
    value=await strict_json_value(request,**options)
    if not isinstance(value,dict): raise HTTPException(422,'JSON object required')
    return value

async def strict_json_array(request,*,max_items=1000,**options):
    if type(max_items) is not int or not 0<=max_items<=10000: raise ValueError('Invalid array budget')
    value=await strict_json_value(request,**options)
    if not isinstance(value,list) or len(value)>max_items: raise HTTPException(422,'Invalid JSON array')
    return value

def json_object_contract(value,*,required=(),allowed=None):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required) or allowed is not None and (not isinstance(allowed,(tuple,list)) or len(allowed)>1000 or any(not isinstance(k,str) for k in allowed) or not set(required)<=set(allowed)): raise ValueError('Invalid field policy')
    if not isinstance(value,dict) or not set(required)<=value.keys() or allowed is not None and not value.keys()<=set(allowed): raise HTTPException(422,'Invalid JSON object fields')
    return value

async def strict_json_fields(request,*,required=(),allowed=None,**options):
    return json_object_contract(await strict_json_object(request,**options),required=required,allowed=allowed)

def strict_json_dependency(*,max_bytes=65536,allow_suffix=False,required=(),allowed=None,max_messages=10000,timeout=10):
    validate_json_limit(max_bytes);json_object_contract(dict.fromkeys(required),required=required,allowed=allowed)
    if type(allow_suffix) is not bool: raise ValueError('Invalid suffix policy')
    from .http_request_size_limit import validate_message_budget
    import math
    validate_message_budget(max_messages)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
        raise ValueError("Invalid JSON intake deadline")
    async def dependency(request:Request):
        return await strict_json_fields(request,required=required,allowed=allowed,max_bytes=max_bytes,
                                        allow_suffix=allow_suffix,max_messages=max_messages,timeout=timeout)
    return dependency
