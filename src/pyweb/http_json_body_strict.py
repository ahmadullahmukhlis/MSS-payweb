import json
from fastapi import Request,HTTPException

async def strict_json(request:Request,*,max_bytes=65536,max_messages=10000,timeout=10,max_depth=64,max_nodes=100000):
    """Compatibility entry point for the shared strict request admission path."""
    return await strict_json_value(request,max_bytes=max_bytes,
                                   max_messages=max_messages,timeout=timeout,max_depth=max_depth,max_nodes=max_nodes)

def validate_json_limit(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid JSON byte budget')
    return max_bytes

def validate_json_complexity(max_depth,max_nodes):
    if type(max_depth) is not int or not 0<=max_depth<=128 or type(max_nodes) is not int or not 1<=max_nodes<=1000000:
        raise ValueError("Invalid JSON complexity policy")


def validate_decoded_json(value,*,max_depth=64,max_nodes=100000):
    """Check decoded values using depth-limited traversal, without recursion."""
    validate_json_complexity(max_depth,max_nodes)
    from itertools import chain
    from math import isfinite
    stack=[(iter((value,)),0)]
    count=0
    while stack:
        iterator,depth=stack[-1]
        try:item=next(iterator)
        except StopIteration:
            stack.pop()
            continue
        count+=1
        if count>max_nodes or depth>max_depth:
            raise ValueError("JSON complexity limit exceeded")
        if isinstance(item,str):
            item.encode("utf-8",errors="strict")
        elif isinstance(item,dict):
            if any(not isinstance(key,str) for key in item):raise ValueError("Expected string JSON keys")
            # Count keys as well as values, and reject unpaired surrogates in keys.
            stack.append((chain.from_iterable(item.items()),depth+1))
        elif isinstance(item,list):
            stack.append((iter(item),depth+1))
        elif type(item) is float:
            if not isfinite(item):raise ValueError("Nonfinite JSON number")
        elif item is not None and type(item) not in (int,bool):
            raise ValueError("Expected JSON value")
    return value


def decode_strict_json(body,*,max_bytes=65536,max_depth=64,max_nodes=100000):
    from math import isfinite
    validate_json_limit(max_bytes)
    validate_json_complexity(max_depth,max_nodes)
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
    try:
        value=json.loads(body.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid,parse_float=number)
        return validate_decoded_json(value,max_depth=max_depth,max_nodes=max_nodes)
    except (ValueError,UnicodeError,RecursionError) as exc: raise ValueError('Invalid JSON') from exc

def json_content_type(request,*,allow_suffix=False):
    from .http_media_type_validation import content_type_from_headers,require_utf8,is_json
    if type(allow_suffix) is not bool: raise ValueError('Invalid suffix policy')
    try:
        raw=content_type_from_headers(request.headers.getlist('content-type'));kind=require_utf8(raw)
        if kind!='application/json' and not (allow_suffix and is_json(kind)): raise ValueError('Unsupported media')
        return kind
    except ValueError: raise HTTPException(415,'Unsupported JSON media',headers={'Cache-Control':'no-store'}) from None

async def read_json_bytes(request,*,max_bytes=65536,allow_suffix=False,
                          max_messages=10000,timeout=10):
    json_content_type(request,allow_suffix=allow_suffix)
    return await read_admitted_bytes(request,max_bytes=max_bytes,max_messages=max_messages,
                                     timeout=timeout,media_label="JSON")

async def read_admitted_bytes(request,*,max_bytes,max_messages=10000,timeout=10,media_label="Request"):
    """Shared bounded request-body reader; callers must validate Content-Type."""
    import asyncio
    import math
    from .http_request_size_limit import read_checked_body,validate_message_budget
    validate_json_limit(max_bytes)
    validate_message_budget(max_messages)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
        raise ValueError("Invalid JSON intake deadline")
    encodings=request.headers.getlist("content-encoding")
    private={"Cache-Control":"no-store"}
    if encodings and [v.strip().lower() for v in encodings]!=["identity"]:
        raise HTTPException(415,f"Unsupported {media_label} encoding",headers=private)
    timer=asyncio.timeout(timeout)
    try:
        async with timer:
            cached=getattr(request,"_body",None)
            messages=0
            if cached is not None:
                original=getattr(request,"_pyweb_checked_message_count",1)
                if original>max_messages:
                    raise OverflowError("Request message budget exceeded")
                async def receive_cached():
                    return {"type":"http.request","body":cached,"more_body":False}
                receive=receive_cached
            elif getattr(request,"_stream_consumed",False):
                raise ValueError("Request stream already consumed")
            else:
                # The stream belongs to this intake once reading begins. A
                # failed or concurrent second intake cannot resume mid-body.
                request._stream_consumed=True
                async def receive():
                    nonlocal messages
                    messages+=1
                    return await request.receive()
            body=await read_checked_body(request.scope,receive,
                                         max_bytes=max_bytes,max_messages=max_messages)
        if timer.expired():
            raise HTTPException(408,f"{media_label} intake timed out",headers=private)
        if body is None:
            raise ValueError("Disconnected")
        if cached is None:
            request._body=body
            request._pyweb_checked_message_count=messages
        return body
    except TimeoutError:
        if timer.expired():
            raise HTTPException(408,f"{media_label} intake timed out",headers=private) from None
        raise
    except OverflowError:
        raise HTTPException(413,f"{media_label} body too large",headers=private) from None
    except ValueError:
        raise HTTPException(400,f"Invalid {media_label} body framing",headers=private) from None

async def strict_json_value(request,*,max_bytes=65536,allow_suffix=False,
                            max_messages=10000,timeout=10,max_depth=64,max_nodes=100000):
    validate_json_complexity(max_depth,max_nodes)
    body=await read_json_bytes(request,max_bytes=max_bytes,allow_suffix=allow_suffix,
                               max_messages=max_messages,timeout=timeout)
    try:return decode_strict_json(body,max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)
    except ValueError:raise HTTPException(400,"Invalid JSON",headers={"Cache-Control":"no-store"}) from None

async def strict_json_object(request,**options):
    value=await strict_json_value(request,**options)
    if not isinstance(value,dict): raise HTTPException(422,'JSON object required',headers={'Cache-Control':'no-store'})
    return value

async def strict_json_array(request,*,max_items=1000,**options):
    if type(max_items) is not int or not 0<=max_items<=10000: raise ValueError('Invalid array budget')
    value=await strict_json_value(request,**options)
    if not isinstance(value,list) or len(value)>max_items: raise HTTPException(422,'Invalid JSON array',headers={'Cache-Control':'no-store'})
    return value

def _field_policy(required,allowed):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required) or allowed is not None and (not isinstance(allowed,(tuple,list)) or len(allowed)>1000 or any(not isinstance(k,str) for k in allowed) or not set(required)<=set(allowed)): raise ValueError('Invalid field policy')
    return tuple(required),None if allowed is None else tuple(allowed)


def json_object_contract(value,*,required=(),allowed=None):
    required,allowed=_field_policy(required,allowed)
    if not isinstance(value,dict) or not set(required)<=value.keys() or allowed is not None and not value.keys()<=set(allowed): raise HTTPException(422,'Invalid JSON object fields',headers={'Cache-Control':'no-store'})
    return value

async def strict_json_fields(request,*,required=(),allowed=None,**options):
    required,allowed=_field_policy(required,allowed)
    return json_object_contract(await strict_json_object(request,**options),required=required,allowed=allowed)

def strict_json_dependency(*,max_bytes=65536,allow_suffix=False,required=(),allowed=None,max_messages=10000,timeout=10,max_depth=64,max_nodes=100000):
    validate_json_limit(max_bytes);required,allowed=_field_policy(required,allowed)
    validate_json_complexity(max_depth,max_nodes)
    required=tuple(required)
    allowed=None if allowed is None else tuple(allowed)
    if type(allow_suffix) is not bool: raise ValueError('Invalid suffix policy')
    from .http_request_size_limit import validate_message_budget
    import math
    validate_message_budget(max_messages)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
        raise ValueError("Invalid JSON intake deadline")
    async def dependency(request:Request):
        return await strict_json_fields(request,required=required,allowed=allowed,max_bytes=max_bytes,
                                        allow_suffix=allow_suffix,max_messages=max_messages,timeout=timeout,
                                        max_depth=max_depth,max_nodes=max_nodes)
    return dependency
