from fastapi import Depends,Request,HTTPException
from urllib.parse import urlsplit
def protected_router(components,current_user,*,origin):
    p=urlsplit(origin)
    if p.scheme!="https" or not p.hostname or p.path or p.query or p.fragment or p.username is not None or p.password is not None:raise ValueError("HTTPS origin required")
    async def verify(request:Request):
        if request.method not in ("GET","HEAD","OPTIONS") and request.headers.getlist("origin")!=[origin]:raise HTTPException(403,"Origin denied")
    from fastapi import APIRouter
    router=APIRouter(dependencies=[Depends(verify)])
    router.include_router(components.router(current_user))
    return router
