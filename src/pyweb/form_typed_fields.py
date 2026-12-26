"""An opt-in browser form contract over the existing strict FormData parser."""
from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Mapping
from fastapi import Request,Depends,HTTPException
from starlette.concurrency import run_in_threadpool
from .form_urlencoded import FormData
from .orm_tools import sync_call
import asyncio,re
from copy import deepcopy

_MISSING=object()
@dataclass(frozen=True)
class Field:
    parser:object=str
    required:bool=True
    multiple:bool=False
    allow_blank:bool=False
    maximum:int=32
    default:object=_MISSING

def form_field_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}",name):raise ValueError("Invalid form field name")
    return name

def form_field_spec(spec):
    if not isinstance(spec,Field) or not callable(spec.parser) or any(type(v) is not bool for v in (spec.required,spec.multiple,spec.allow_blank)) or type(spec.maximum) is not int or not 1<=spec.maximum<=1000:raise ValueError("Invalid form field")
    if spec.required and spec.default is not _MISSING:raise ValueError("Required field cannot have a default")
    return spec

def form_schema(fields):
    if not isinstance(fields,Mapping) or not 1<=len(fields)<=100:raise ValueError("Invalid form schema")
    return MappingProxyType({form_field_name(k):form_field_spec(v) for k,v in fields.items()})

def form_scalar(form,name,spec):
    spec=form_field_spec(spec)
    values=form.values(form_field_name(name))
    if len(values)>1:raise ValueError("Repeated scalar field")
    if not values:
        if spec.required:raise ValueError("Required field missing")
        return _MISSING if spec.default is _MISSING else deepcopy(spec.default)
    if not spec.allow_blank and not values[0].strip():raise ValueError("Blank field")
    return sync_call(spec.parser,values[0])

def form_repeated(form,name,spec):
    spec=form_field_spec(spec)
    values=form.values(form_field_name(name))
    if len(values)>spec.maximum:raise ValueError("Too many field values")
    if not values:
        if spec.required:raise ValueError("Required field missing")
        return _MISSING if spec.default is _MISSING else deepcopy(spec.default)
    if not spec.allow_blank and any(not v.strip() for v in values):raise ValueError("Blank field")
    return [sync_call(spec.parser,v) for v in values]

def form_typed_result(form,fields):
    if not isinstance(form,FormData):raise TypeError("Expected FormData")
    fields=form_schema(fields)
    if set(form.keys())-set(fields):raise ValueError("Unexpected form field")
    result={}
    for name,spec in fields.items():
        value=(form_repeated if spec.multiple else form_scalar)(form,name,spec)
        if value is not _MISSING:result[name]=value
    return result

def form_typed_limits(*,max_bytes=65536,max_fields=100,seconds=10):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(max_fields) is not int or not 1<=max_fields<=1000 or type(seconds) not in (int,float) or not 0<seconds<=120:raise ValueError("Invalid form intake limits")
    return {"max_bytes":max_bytes,"max_fields":max_fields,"seconds":float(seconds)}

async def form_typed_read(request,**limits):
    policy=form_typed_limits(**limits)
    seconds=policy.pop("seconds")
    enc=request.headers.getlist("content-encoding")
    if enc and enc!=["identity"]:raise HTTPException(415,"Unsupported form encoding",headers={"Cache-Control":"no-store"})
    try:
        async with asyncio.timeout(seconds):
            return await FormData.from_request(request,**policy)
    except TimeoutError:raise HTTPException(408,"Form request timed out",headers={"Cache-Control":"no-store"}) from None

async def form_typed_resolve(request,user,fields,authorize,**limits):
    headers={"Cache-Control":"no-store"}
    if user is None or await run_in_threadpool(sync_call,authorize,user,request) is not True:raise HTTPException(403,"Forbidden",headers=headers)
    form=await form_typed_read(request,**limits)
    try:return await run_in_threadpool(form_typed_result,form,fields)
    except (ValueError,OverflowError):raise HTTPException(422,"Form validation failed",headers=headers) from None

def form_typed_dependency(current_user,authorize,fields,**limits):
    if not callable(current_user) or not callable(authorize):raise TypeError("Authentication and policy required")
    fields=form_schema(fields);policy=form_typed_limits(**limits)
    async def resolve(request:Request,user=Depends(current_user)):
        return await form_typed_resolve(request,user,fields,authorize,**policy)
    return resolve


async def form_typed_resolve_async_policy(request,user,fields,authorize,**limits):
    """Check awaitable or synchronous policy before reading the request body."""
    import inspect
    headers={"Cache-Control":"no-store"}
    if user is None:
        raise HTTPException(403,"Forbidden",headers=headers)
    if not callable(authorize):
        raise TypeError("Expected authorization policy")
    if inspect.iscoroutinefunction(authorize) or inspect.iscoroutinefunction(getattr(authorize,"__call__",None)):
        decision=await authorize(user,request)
    else:
        decision=await run_in_threadpool(authorize,user,request)
        if inspect.isawaitable(decision):decision=await decision
    if decision is not True:
        raise HTTPException(403,"Forbidden",headers=headers)
    form=await form_typed_read(request,**limits)
    try:return await run_in_threadpool(form_typed_result,form,fields)
    except (ValueError,OverflowError):raise HTTPException(422,"Form validation failed",headers=headers) from None


def form_typed_async_policy_dependency(current_user,authorize,fields,**limits):
    if not callable(current_user) or not callable(authorize):
        raise TypeError("Authentication and policy required")
    fields=form_schema(fields)
    policy=form_typed_limits(**limits)
    async def resolve(request:Request,user=Depends(current_user)):
        return await form_typed_resolve_async_policy(request,user,fields,authorize,**policy)
    return resolve
