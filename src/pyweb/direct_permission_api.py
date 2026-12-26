"""Opt-in HTTP management of direct and inherited user permissions."""
import re
from typing import Annotated
from fastapi import APIRouter,Depends,HTTPException,Path,Query
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .auth import User
from .direct_authorization import DirectAuthorization,UserPermission
from .fortify import AccountRoute
from .orm_tools import sync_call

Name=Annotated[str,Field(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
PathName=Annotated[str,Path(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
Uid=Annotated[int,Path(gt=0,lt=2**63)]
Cursor=Annotated[str,Query(max_length=100,pattern=r"^(?:[a-z][a-z0-9_.:-]{0,99})?$")]
Limit=Annotated[int,Query(ge=1,le=100)]

class Checks(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    permissions:list[Name]=Field(min_length=1,max_length=100)

class Change(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    permissions:list[Name]=Field(max_length=100)
    confirmed:bool

def direct_permission_router(service,current_user,*,recent_user=None,authorize=None):
    if not isinstance(service,DirectAuthorization) or not callable(current_user):
        raise TypeError("Direct permission service and authentication required")
    if authorize is not None and (not callable(authorize) or not callable(recent_user)):
        raise TypeError("Explicit policy and recent authentication required")
    router=APIRouter(prefix="/account/direct-access",route_class=AccountRoute)

    def uid(user):
        value=user.get("id") if isinstance(user,dict) else None
        if type(value) is not int or not 1<=value<2**63:
            raise HTTPException(401,"Authentication required")
        return value

    def page(target,after,limit):
        with service.db.transaction() as s:
            rows=list(s.scalars(select(UserPermission.permission).where(
                UserPermission.user_id==target,UserPermission.permission>after
            ).order_by(UserPermission.permission).limit(limit+1)))
        return {"data":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}

    def decisions(target,data):
        try:result=service.decisions(target,data.permissions)
        except ValueError:raise HTTPException(422,"Invalid permission selection") from None
        return {"decisions":result,"all":all(result.values()),"any":any(result.values())}

    @router.get("/permissions")
    def effective(after:Cursor="",limit:Limit=50,user=Depends(current_user)):
        return service.permission_page(uid(user),after=after,limit=limit)

    @router.get("/direct")
    def direct(after:Cursor="",limit:Limit=50,user=Depends(current_user)):
        return page(uid(user),after,limit)

    @router.get("/sources/{permission}")
    def sources(permission:PathName,user=Depends(current_user)):
        return service.sources(uid(user),permission)

    @router.post("/check")
    def check(data:Checks,user=Depends(current_user)):
        return decisions(uid(user),data)

    if authorize is not None:
        def permit(user,action,target):
            uid(user)
            if sync_call(authorize,user,action,target) is not True:
                raise HTTPException(403,"Direct permission administration denied")

        def exists(target):
            with service.db.transaction() as s:
                if s.get(User,target) is None:raise HTTPException(404,"User unavailable")

        @router.get("/users/{target}/direct")
        def admin_direct(target:Uid,after:Cursor="",limit:Limit=50,user=Depends(current_user)):
            permit(user,"direct.list",target);exists(target)
            return page(target,after,limit)

        @router.get("/users/{target}/effective")
        def admin_effective(target:Uid,after:Cursor="",limit:Limit=50,user=Depends(current_user)):
            permit(user,"effective.list",target);exists(target)
            return service.permission_page(target,after=after,limit=limit)

        @router.get("/users/{target}/sources/{permission}")
        def admin_sources(target:Uid,permission:PathName,user=Depends(current_user)):
            permit(user,"sources.read",(target,permission));exists(target)
            return service.sources(target,permission)

        @router.post("/users/{target}/check")
        def admin_check(target:Uid,data:Checks,user=Depends(current_user)):
            permit(user,"decisions.read",(target,tuple(data.permissions)));exists(target)
            return decisions(target,data)

        def mutate(user,target,data,mode):
            if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
            selected=tuple(data.permissions)
            if len(set(selected))!=len(selected) or (not selected and mode!="sync"):
                raise HTTPException(422,"Invalid permission selection")
            permit(user,"direct."+mode,(target,selected))
            try:return getattr(service,mode+"_direct")(target,selected)
            except ValueError:raise HTTPException(422,"Unknown user or permission") from None
            except IntegrityError:raise HTTPException(409,"Permission state conflict") from None

        @router.post("/users/{target}/grant")
        def grant(target:Uid,data:Change,user=Depends(recent_user)):
            return mutate(user,target,data,"grant")

        @router.post("/users/{target}/revoke")
        def revoke(target:Uid,data:Change,user=Depends(recent_user)):
            return mutate(user,target,data,"revoke")

        @router.put("/users/{target}/sync")
        def sync(target:Uid,data:Change,user=Depends(recent_user)):
            return mutate(user,target,data,"sync")
    return router

def install_direct_permissions(app,auth,*,authorize=None,prefix="/api"):
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid direct permission prefix")
    existing=getattr(app.state,"mss_direct_permissions",None)
    if existing is not None:
        if app.state.mss_direct_permissions_config!=(auth,authorize,prefix):
            raise ValueError("Direct permissions already installed with different configuration")
        return existing
    service=DirectAuthorization(auth.db)
    router=direct_permission_router(service,auth.current_user,recent_user=getattr(auth,"recent_user",None),authorize=authorize)
    app.include_router(router,prefix=prefix)
    app.state.mss_direct_permissions=service
    app.state.mss_direct_permissions_config=(auth,authorize,prefix)
    return service
