from fastapi import Request,HTTPException

def limit_dependency(limiter,identity,*,namespace):
    if not isinstance(namespace,str) or not namespace or not callable(identity):raise ValueError("Invalid limiter configuration")
    async def check(request:Request):
        key=identity(request)
        if not isinstance(key,str) or not key or len(key)>256:raise HTTPException(400,"Invalid rate limit identity")
        if not limiter.allow(namespace+":"+key):raise HTTPException(429,"Rate limit exceeded")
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
    return {"allowed":limiter.allow(key) is True,"namespace":namespace}

def require_allowed(limiter,namespace,identity):
    try:decision=rate_decision(limiter,namespace,identity)
    except ValueError:raise HTTPException(400,"Invalid rate limit identity") from None
    if not decision["allowed"]:raise HTTPException(429,"Rate limit exceeded")
    return True

def strict_limit_dependency(limiter,identity,*,namespace):
    import inspect,asyncio
    validate_namespace(namespace)
    if not callable(identity):raise TypeError("Identity resolver required")
    async def check(request:Request):
        value=identity(request)
        if inspect.isawaitable(value):value=await value
        return await asyncio.to_thread(require_allowed,limiter,namespace,value)
    return check

def compose_identities(*identities):
    import json,hashlib,inspect
    if not 1<=len(identities)<=8 or any(not callable(fn) for fn in identities):raise ValueError("Invalid identity resolvers")
    async def resolve(request):
        values=[]
        for fn in identities:
            v=fn(request)
            if inspect.isawaitable(v):v=await v
            values.append(validate_identity(v))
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
    checks=tuple(strict_limit_dependency(limiter,identity,namespace=namespace) for limiter,identity,namespace in validate_policies(policies))
    async def check(request:Request):
        for dependency in checks:await dependency(request)
        return True
    return check

def policy_names(policies):
    return tuple(namespace for _,_,namespace in validate_policies(policies))

