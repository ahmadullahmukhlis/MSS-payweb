from fastapi import Request,HTTPException

from inspect import isawaitable,iscoroutinefunction
from starlette.concurrency import run_in_threadpool

_PRIVATE={"Cache-Control":"no-store"}

async def _invoke(fn,*args):
    result=await fn(*args) if iscoroutinefunction(fn) else await run_in_threadpool(fn,*args)
    return await result if isawaitable(result) else result

def _configuration(limiter,identity,namespace):
    validate_namespace(namespace)
    if not callable(identity) or not callable(getattr(limiter,"allow",None)):
        raise TypeError("Invalid limiter configuration")

async def _resolve(identity,request):
    try:
        value=await _invoke(identity,request)
        validate_identity(value)
        value.encode("utf-8")
        return value
    except (ValueError,UnicodeError):
        raise HTTPException(400,"Invalid rate limit identity",headers=_PRIVATE) from None
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503,"Rate limiter unavailable",headers=_PRIVATE) from None

async def _admit(limiter,key):
    try:
        allowed=await _invoke(limiter.allow,key)
    except Exception:
        raise HTTPException(503,"Rate limiter unavailable",headers=_PRIVATE) from None
    if type(allowed) is not bool:
        raise HTTPException(503,"Rate limiter unavailable",headers=_PRIVATE)
    if not allowed:
        raise HTTPException(429,"Rate limit exceeded",headers=_PRIVATE)
    return True

def limit_dependency(limiter,identity,*,namespace):
    # Preserve the legacy raw backend key format for existing deployments.
    _configuration(limiter,identity,namespace)
    async def check(request:Request):
        value=await _resolve(identity,request)
        await _admit(limiter,namespace+":"+value)
    return check

def validate_namespace(namespace):
    import re
    if not isinstance(namespace,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",namespace):raise ValueError("Invalid rate limit namespace")
    return namespace

def validate_identity(identity):
    if not isinstance(identity,str) or not 1<=len(identity)<=256 or any(ord(c)<32 or ord(c)==127 for c in identity):raise ValueError("Invalid rate limit identity")
    return identity

def scoped_key(namespace,identity):
    import hashlib
    return validate_namespace(namespace)+":"+hashlib.sha256(validate_identity(identity).encode("utf-8")).hexdigest()

def rate_decision(limiter,namespace,identity):
    key=scoped_key(namespace,identity)
    from .orm_tools import sync_call
    return {"allowed":sync_call(limiter.allow,key) is True,"namespace":namespace}

def require_allowed(limiter,namespace,identity):
    try:decision=rate_decision(limiter,namespace,identity)
    except ValueError:raise HTTPException(400,"Invalid rate limit identity") from None
    if not decision["allowed"]:raise HTTPException(429,"Rate limit exceeded")
    return True

def strict_limit_dependency(limiter,identity,*,namespace):
    _configuration(limiter,identity,namespace)
    async def check(request:Request):
        return await _admit(limiter,scoped_key(namespace,await _resolve(identity,request)))
    return check

def compose_identities(*identities):
    import json,hashlib
    if not 1<=len(identities)<=8 or any(not callable(fn) for fn in identities):raise ValueError("Invalid identity resolvers")
    async def resolve(request):
        values=[await _resolve(fn,request) for fn in identities]
        return hashlib.sha256(json.dumps(values,separators=(",",":")).encode()).hexdigest()
    return resolve

def validate_policies(policies):
    if not isinstance(policies,(tuple,list)) or not 1<=len(policies)<=16:raise ValueError("Invalid rate limit policies")
    rows=[];names=set()
    for limiter,identity,namespace in policies:
        validate_namespace(namespace)
        if namespace in names or not callable(identity) or not callable(getattr(limiter,"allow",None)):raise ValueError("Invalid rate limit policy")
        names.add(namespace);rows.append((limiter,identity,namespace))
    return tuple(rows)

def multi_limit_dependency(policies):
    rows=validate_policies(policies)
    async def check(request:Request):
        # Validate every identity before consuming any rate-limit permit.
        keys=[scoped_key(namespace,await _resolve(identity,request))
              for limiter,identity,namespace in rows]
        for (limiter,_,_),key in zip(rows,keys):
            await _admit(limiter,key)
        return True
    return check

def policy_names(policies):
    return tuple(namespace for _,_,namespace in validate_policies(policies))

