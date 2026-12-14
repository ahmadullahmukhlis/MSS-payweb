"""Read-only metadata endpoints for administrative interfaces."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .nova_actions import RecordActions
from .nova_counts import resource_counts
from .nova_action_inventory import available_actions

def metadata_router(actions,current_user):
    if not isinstance(actions,RecordActions) or not callable(current_user):raise TypeError("Trusted action registry and resolver required")
    router=APIRouter(prefix="/admin/metadata")
    headers={"Cache-Control":"private, no-store"}
    def run(response,fn):
        response.headers.update(headers)
        try:return fn()
        except ValueError:raise HTTPException(422,"Invalid selection",headers=headers) from None
        except HTTPException as exc:raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**headers}) from None
    @router.get("/counts")
    def counts(response:Response,names:list[str]=Query(min_length=1,max_length=32),user=Depends(current_user)):
        return run(response,lambda:resource_counts(actions.resources,user,names))
    @router.get("/{name}/{identity}/actions")
    def inventory(name:str,identity:int,response:Response,user=Depends(current_user)):
        return run(response,lambda:available_actions(actions,user,name,identity))
    return router
