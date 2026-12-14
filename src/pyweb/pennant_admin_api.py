"""Operator-only feature assignment endpoints."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from pydantic import BaseModel,ConfigDict,Field
from .pennant import Features
from .pennant_bulk import change_assignments
from .pennant_assignment_inventory import assignment_page
class Change(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    feature:str=Field(min_length=1,max_length=100)
    subject:str=Field(min_length=1,max_length=160)
    enabled:bool|None
class Changes(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    changes:list[Change]=Field(min_length=1,max_length=100)
def admin_router(features,current_user,authorize):
    if not isinstance(features,Features) or not callable(current_user) or not callable(authorize):raise TypeError("Trusted policies required")
    router=APIRouter(prefix="/features/admin")
    headers={"Cache-Control":"private, no-store"}
    def run(response,fn):
        response.headers.update(headers)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Access denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid assignment",headers=headers) from None
    @router.get("/{feature}/assignments")
    def inventory(feature:str,response:Response,after:str|None=Query(None,max_length=160),limit:int=Query(100,ge=1,le=500),user=Depends(current_user)):
        return run(response,lambda:assignment_page(features,user,feature,lambda u,n:authorize(u,"inventory",n,None,None),after=after,limit=limit))
    @router.post("/assignments")
    def update(data:Changes,response:Response,user=Depends(current_user)):
        if user is None:raise HTTPException(403,"Access denied",headers=headers)
        return run(response,lambda:{"changed":change_assignments(features,user,[(c.feature,c.subject,c.enabled) for c in data.changes],lambda u,n,s,e:authorize(u,"change",n,s,e))})
    return router
