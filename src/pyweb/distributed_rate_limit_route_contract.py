from fastapi import Request,HTTPException

def limit_dependency(limiter,identity,*,namespace):
    if not isinstance(namespace,str) or not namespace or not callable(identity):raise ValueError("Invalid limiter configuration")
    async def check(request:Request):
        key=identity(request)
        if not isinstance(key,str) or not key or len(key)>256:raise HTTPException(400,"Invalid rate limit identity")
        if not limiter.allow(namespace+":"+key):raise HTTPException(429,"Rate limit exceeded")
    return check
