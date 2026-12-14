"""Opt-in bounded bulk actions using the established record registry."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field,StrictInt
from .nova_actions import RecordActions
from .nova_bulk_actions import execute_bulk

class BulkAction(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    identities:list[StrictInt]=Field(min_length=1,max_length=100)
    data:dict

def bulk_router(service,current_user):
    if not isinstance(service,RecordActions) or not callable(current_user):
        raise TypeError("Trusted action registry and identity resolver required")
    router=APIRouter(prefix="/admin/bulk-actions")
    headers={"Cache-Control":"private, no-store"}
    @router.post("/{name}/{action}")
    def execute(name:str,action:str,request:BulkAction,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        try:return execute_bulk(service,user,name,action,request.identities,request.data)
        except ValueError:raise HTTPException(422,"Invalid selection",headers=headers) from None
        except HTTPException as exc:
            raise HTTPException(exc.status_code,exc.detail,headers={**(exc.headers or {}),**headers}) from None
    return router
