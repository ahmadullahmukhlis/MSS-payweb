"""Opt-in, recent-authenticated role and permission administrative mutations."""
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from .authorization import Authorization
from .orm_tools import sync_call

Name = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
PathName = Annotated[str, Path(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
Uid = Annotated[int, Path(gt=0,lt=2**63)]

class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    names:list[Name]=Field(min_length=1,max_length=100)

class Replacement(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    names:list[Name]=Field(max_length=100)
    confirmed:bool

def authorization_mutation_router(service,recent_user,authorize):
    """Authorize every action and exact proposed target before calling the service.

    Applications must provide a trusted policy that prevents privilege escalation
    and protects their administrator roles; no administrative policy is implicit.
    """
    if not isinstance(service,Authorization) or not callable(recent_user) or not callable(authorize):
        raise TypeError("Authorization service, recent authentication and policy required")
    router=APIRouter(prefix="/account/authorization-admin",tags=["authorization-admin"])
    safe={"Cache-Control":"private, no-store"}

    def run(response,user,action,target,operation):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required",headers=safe)
        if sync_call(authorize,user,action,target) is not True:
            raise HTTPException(403,"Administrative operation denied",headers=safe)
        response.headers.update(safe)
        try:
            return operation()
        except ValueError:
            raise HTTPException(422,"Invalid role or permission selection",headers=safe) from None
        except IntegrityError:
            raise HTTPException(409,"Authorization state conflict",headers=safe) from None

    def names(data):
        if len(set(data.names))!=len(data.names):
            raise HTTPException(422,"Duplicate names",headers=safe)
        return tuple(data.names)

    def replacement(data):
        if data.confirmed is not True:
            raise HTTPException(403,"Replacement confirmation required",headers=safe)
        return names(data)

    @router.post("/roles",status_code=201)
    def create_roles(data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"roles.create",selected,lambda:{"created":service.create_roles(selected)})

    @router.post("/permissions",status_code=201)
    def create_permissions(data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"permissions.create",selected,lambda:{"created":service.create_permissions(selected)})

    @router.delete("/roles/{role}")
    def delete_role(role:PathName,response:Response,user=Depends(recent_user)):
        return run(response,user,"roles.delete",role,lambda:{"deleted":service.delete_role(role)})

    @router.delete("/permissions/{permission}")
    def delete_permission(permission:PathName,response:Response,user=Depends(recent_user)):
        return run(response,user,"permissions.delete",permission,lambda:{"deleted":service.delete_permission(permission)})

    @router.post("/roles/{role}/grant")
    def grant(role:PathName,data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"roles.grant",(role,selected),lambda:{"selected":service.grant_many(role,selected)})

    @router.post("/roles/{role}/revoke")
    def revoke(role:PathName,data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"roles.revoke",(role,selected),lambda:{"removed":service.revoke_many(role,selected)})

    @router.put("/roles/{role}/permissions")
    def sync_permissions(role:PathName,data:Replacement,response:Response,user=Depends(recent_user)):
        selected=replacement(data)
        return run(response,user,"roles.sync",(role,selected),lambda:service.sync_role_permissions(role,selected))

    @router.post("/users/{uid}/assign")
    def assign(uid:Uid,data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"users.assign",(uid,selected),lambda:{"selected":service.assign_many(uid,selected)})

    @router.post("/users/{uid}/unassign")
    def unassign(uid:Uid,data:Selection,response:Response,user=Depends(recent_user)):
        selected=names(data)
        return run(response,user,"users.unassign",(uid,selected),lambda:{"removed":service.unassign_many(uid,selected)})

    @router.put("/users/{uid}/roles")
    def sync_roles(uid:Uid,data:Replacement,response:Response,user=Depends(recent_user)):
        selected=replacement(data)
        return run(response,user,"users.sync",(uid,selected),lambda:service.sync_roles(uid,selected))

    return router
