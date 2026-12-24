"""Opt-in operator API for machine credentials; never returns token digests."""
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from .passport_machine_admin import MachineClientAdmin,machine_expiry_report
from .passport_scope_inventory import scope_inventory_batch_report
from .oauth import SAFE
from .passport_machine_retention import expired_grant_selection
from pydantic import BaseModel,ConfigDict,Field

class RetentionInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    clients:list[str]=Field(min_length=1,max_length=100)
    limit:int=Field(default=250,ge=1,le=500)

def admin_router(service,current_user):
    if not isinstance(service,MachineClientAdmin) or not callable(current_user):
        raise TypeError("Machine administration and authenticated resolver required")
    router=APIRouter(prefix="/oauth/machine/admin")
    def run(response,fn):
        response.headers.update(SAFE)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Access denied",headers=SAFE) from None
        except ValueError:raise HTTPException(422,"Invalid client",headers=SAFE) from None
    @router.get("/reports/expiry")
    def expiry(response:Response,clients:list[str]=Query(min_length=1,max_length=100),user=Depends(current_user)):
        return run(response,lambda:machine_expiry_report(service,user,clients))

    @router.get("/reports/scopes")
    def scopes(response:Response,clients:list[str]=Query(min_length=1,max_length=100),
               limit:int=Query(5000,ge=1,le=5000),user=Depends(current_user)):
        def permit(actor,client):
            service._permit(actor,client,"inventory")
            return True
        return run(response,lambda:scope_inventory_batch_report(service.credentials,user,clients,permit,limit=limit))

    @router.get("/retention/expired")
    def retention_preview(response:Response,clients:list[str]=Query(min_length=1,max_length=100),
                          limit:int=Query(250,ge=1,le=500),user=Depends(current_user)):
        def permit(actor,client,action):
            service._permit(actor,client,"inventory")
            return True
        return run(response,lambda:expired_grant_selection(service.credentials,clients,actor=user,
            authorize=permit,limit=limit,dry_run=True))

    @router.post("/retention/expired")
    def retention_prune(data:RetentionInput,response:Response,user=Depends(current_user)):
        def permit(actor,client,action):
            service._permit(actor,client,"revoke")
            return True
        return run(response,lambda:expired_grant_selection(service.credentials,data.clients,actor=user,
            authorize=permit,limit=data.limit))

    @router.get("/{client_id}")
    def inventory(client_id:str,response:Response,user=Depends(current_user)):
        return run(response,lambda:service.inventory(user,client_id))
    @router.delete("/{client_id}/tokens")
    def revoke(client_id:str,response:Response,user=Depends(current_user)):
        return run(response,lambda:{"revoked":service.revoke_all(user,client_id)})
    return router
