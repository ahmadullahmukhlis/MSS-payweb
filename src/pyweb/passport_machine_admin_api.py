"""Opt-in operator API for machine credentials; never returns token digests."""
from fastapi import APIRouter,Depends,HTTPException,Response
from .passport_machine_admin import MachineClientAdmin
from .oauth import SAFE

def admin_router(service,current_user):
    if not isinstance(service,MachineClientAdmin) or not callable(current_user):
        raise TypeError("Machine administration and authenticated resolver required")
    router=APIRouter(prefix="/oauth/machine/admin")
    def run(response,fn):
        response.headers.update(SAFE)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Access denied",headers=SAFE) from None
        except ValueError:raise HTTPException(422,"Invalid client",headers=SAFE) from None
    @router.get("/{client_id}")
    def inventory(client_id:str,response:Response,user=Depends(current_user)):
        return run(response,lambda:service.inventory(user,client_id))
    @router.delete("/{client_id}/tokens")
    def revoke(client_id:str,response:Response,user=Depends(current_user)):
        return run(response,lambda:{"revoked":service.revoke_all(user,client_id)})
    return router
