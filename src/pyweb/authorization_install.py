"""Opt-in role/permission integration with separate self-service and admin policies."""
import re
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from .authorization import Authorization, UserRole, RoleGrant
from .authorization_inventory_api import authorization_inventory_router
from .authorization_mutation_api import authorization_mutation_router
from .fortify import AccountRoute
from .direct_authorization import DirectAuthorization

Name=Annotated[str,Field(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
class Checks(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    permissions:list[Name]=Field(min_length=1,max_length=100)

def self_access_router(service,current_user):
    router=APIRouter(prefix="/account/access",route_class=AccountRoute)
    def identity(user):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required")
        return uid
    def page(uid,kind,after,limit):
        if kind=="permissions" and isinstance(service,DirectAuthorization):
            return service.permission_page(uid,after=after,limit=limit)
        key=UserRole.role if kind=="roles" else RoleGrant.permission
        stmt=select(key)
        if kind=="permissions":
            stmt=stmt.join(UserRole,UserRole.role==RoleGrant.role).distinct()
        stmt=stmt.where(UserRole.user_id==uid,key>after).order_by(key).limit(limit+1)
        with service.db.transaction() as s:
            rows=list(s.scalars(stmt))
        return {"data":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}
    @router.get("/roles")
    def roles(after:str=Query("",max_length=100,pattern=r"^(?:[a-z][a-z0-9_.:-]{0,99})?$"),limit:int=Query(50,ge=1,le=100),user=Depends(current_user)):
        return page(identity(user),"roles",after,limit)
    @router.get("/permissions")
    def permissions(after:str=Query("",max_length=100,pattern=r"^(?:[a-z][a-z0-9_.:-]{0,99})?$"),limit:int=Query(50,ge=1,le=100),user=Depends(current_user)):
        return page(identity(user),"permissions",after,limit)
    @router.post("/check")
    def check(data:Checks,user=Depends(current_user)):
        uid=identity(user)
        if len(set(data.permissions))!=len(data.permissions):
            raise HTTPException(422,"Duplicate permissions")
        if isinstance(service,DirectAuthorization):
            decisions=service.decisions(uid,data.permissions)
            return {"decisions":decisions,"all":all(decisions.values()),"any":any(decisions.values())}
        with service.db.transaction() as s:
            granted=set(s.scalars(select(RoleGrant.permission).join(UserRole,UserRole.role==RoleGrant.role).where(UserRole.user_id==uid,RoleGrant.permission.in_(data.permissions)).distinct()))
        return {"decisions":{p:p in granted for p in data.permissions},"all":set(data.permissions)<=granted,"any":bool(granted)}
    return router

def install_authorization(app,auth,*,inventory_policy=None,mutation_policy=None,prefix="/api",direct=False):
    """Install only self-service by default; administration requires explicit policies."""
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):
        raise ValueError("Invalid authorization prefix")
    if type(direct) is not bool:raise ValueError("Invalid direct permission mode")
    for policy in (inventory_policy,mutation_policy):
        if policy is not None and not callable(policy):raise TypeError("Invalid authorization policy")
    if not callable(getattr(auth,"current_user",None)):raise TypeError("Authentication required")
    recent=getattr(auth,"recent_user",None)
    if mutation_policy is not None and not callable(recent):
        raise ValueError("Install Fortify recent authentication before administration")
    config=(auth,prefix,direct,inventory_policy,mutation_policy)
    if getattr(app.state,"mss_authorization_installed",False):
        if getattr(app.state,"mss_authorization_config",None)!=config:raise ValueError("Authorization already installed with different configuration")
        return False
    service=DirectAuthorization(auth.db) if direct else Authorization(auth.db)
    routers=[self_access_router(service,auth.current_user)]
    if inventory_policy is not None:routers.append(authorization_inventory_router(service,auth.current_user,inventory_policy))
    if mutation_policy is not None:routers.append(authorization_mutation_router(service,recent,mutation_policy))
    for router in routers:app.include_router(router,prefix=prefix)
    app.state.mss_authorization_config=config
    app.state.mss_authorization=service
    app.state.mss_authorization_installed=True
    return True
