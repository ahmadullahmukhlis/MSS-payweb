"""Opt-in reviewed assignment transitions; None means no stored override."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .pennant import Features
from .pennant_conditional import preview_assignment_states,compare_assignment_states
from .orm_tools import sync_call

HEADERS={"Cache-Control":"private, no-store"}

class StateChange(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    feature:str=Field(min_length=1,max_length=100)
    subject:str=Field(min_length=1,max_length=160)
    expected:bool|None
    replacement:bool|None

class StatePlan(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    changes:list[StateChange]=Field(min_length=1,max_length=100)

class StateApply(StatePlan):
    digest:str=Field(pattern=r"^[a-f0-9]{64}$")
    confirmed:bool

def assignment_review_router(features,current_user,authorize):
    if not isinstance(features,Features) or not callable(current_user) or not callable(authorize):
        raise TypeError("Feature catalog and trusted policies required")
    router=APIRouter(prefix="/features/admin/assignment-plan")

    def run(user,data,response,apply):
        response.headers.update(HEADERS)
        if user is None:raise HTTPException(403,"Assignment denied",headers=HEADERS)
        rows=[(c.feature,c.subject,c.expected,c.replacement) for c in data.changes]
        def permit(actor,name,subject,replacement):
            if not apply and sync_call(authorize,actor,"inventory",name,subject,None) is not True:
                return False
            return sync_call(authorize,actor,"change" if apply else "review",name,subject,replacement) is True
        try:
            if not apply:return preview_assignment_states(features,user,rows,permit)
            result=compare_assignment_states(features,user,rows,authorize=permit,confirmed=data.confirmed,
                                             expected_digest=data.digest)
        except PermissionError:raise HTTPException(403,"Assignment denied",headers=HEADERS) from None
        except ValueError:raise HTTPException(422,"Invalid assignment plan",headers=HEADERS) from None
        except NotImplementedError:raise HTTPException(501,"Conditional storage unsupported",headers=HEADERS) from None
        if not result:raise HTTPException(409,"Assignment state changed",headers=HEADERS)
        return {"changed":len(rows)}

    @router.post("/review")
    def review(data:StatePlan,response:Response,user=Depends(current_user)):
        return run(user,data,response,False)

    @router.post("/apply")
    def apply(data:StateApply,response:Response,user=Depends(current_user)):
        return run(user,data,response,True)
    return router
