"""Opt-in reviewed Redis queue operations with explicit authorization.

Inventory permission applies to all jobs in the selected queue/state.
Use a trusted authentication dependency and CSRF protection for cookie auth.
Review digests bind inputs, not historical revisions or operator identity.
"""
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
from typing import Annotated
from .horizon_redis_reports import _registry,HEADERS
from .redis_queue_inventory import queue_inventory
from .redis_queue_schedule import ScheduleChange,pending_schedule,review_schedule,apply_schedule
from .redis_queue_bulk_transitions import JobTransition,review_transitions,apply_transitions
from .orm_tools import sync_call


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)


class Selection(Strict):
    identities:list[Annotated[str,Field(pattern=r"^[a-f0-9]{32}$")]]=Field(min_length=1,max_length=100)

    @field_validator("identities")
    @classmethod
    def unique_ids(cls,values):
        if len(values)!=len(set(values)):raise ValueError("Duplicate identities")
        return values


class ScheduleRow(Strict):
    id:str=Field(pattern=r"^[a-f0-9]{32}$")
    expected_ms:int=Field(ge=0,le=2**53-1)
    available_ms:int=Field(ge=0,le=2**53-1)


class SchedulePlan(Strict):
    changes:list[ScheduleRow]=Field(min_length=1,max_length=100)

    @field_validator("changes")
    @classmethod
    def unique_changes(cls,values):
        if len(values)!=len({row.id for row in values}):raise ValueError("Duplicate identities")
        return values


class ScheduleApply(SchedulePlan):
    digest:str=Field(pattern=r"^[a-f0-9]{64}$")
    confirmed:bool


class TransitionRow(Strict):
    id:str=Field(pattern=r"^[a-f0-9]{32}$")
    action:Literal["cancel","retry"]
    expected_attempt:int=Field(ge=0,le=100)
    delay:int=Field(default=0,ge=0,le=365*86400)

    @model_validator(mode='after')
    def check_action(self):
        if self.action=='cancel' and self.delay:raise ValueError('Cancellation has no delay')
        if self.action=='retry' and not self.expected_attempt:raise ValueError('Retry requires an attempt')
        return self


class TransitionPlan(Strict):
    changes:list[TransitionRow]=Field(min_length=1,max_length=100)

    @field_validator("changes")
    @classmethod
    def unique_changes(cls,values):
        if len(values)!=len({row.id for row in values}):raise ValueError("Duplicate identities")
        return values


class TransitionApply(TransitionPlan):
    digest:str=Field(pattern=r"^[a-f0-9]{64}$")
    confirmed:bool


def redis_review_router(queues,current_user,authorize):
    registry=_registry(queues)
    if not callable(current_user) or not callable(authorize):raise TypeError("Authorization required")
    router=APIRouter(prefix="/horizon/redis")
    def run(name,user,checks,response,callback):
        response.headers.update(HEADERS)
        try:
            if user is None or not 1<=len(name)<=100 or name not in registry:raise PermissionError()
            for action,identity in checks:
                if sync_call(authorize,user,action,name,identity) is not True:raise PermissionError()
            return callback(registry[name])
        except PermissionError:raise HTTPException(403,"Queue operation denied",headers=HEADERS) from None
        except ValueError:raise HTTPException(422,"Invalid queue plan",headers=HEADERS) from None
        except Exception:raise HTTPException(503,"Queue operation unavailable or outcome uncertain",headers=HEADERS) from None

    def require_applied(result):
        if result is not True:raise HTTPException(409,"Queue plan no longer matches",headers=HEADERS)
        return {"changed":True}

    @router.get("/{name}/inventory")
    def inventory(name:str,response:Response,state:Literal["pending","running","terminal"]="pending",
                  offset:int=Query(0,ge=0,le=100000),limit:int=Query(50,ge=1,le=100),user=Depends(current_user)):
        return run(name,user,[("inventory:"+state,None)],response,
                   lambda q:queue_inventory(q,state=state,offset=offset,limit=limit))

    @router.post("/{name}/schedule/status")
    def schedule_status(name:str,data:Selection,response:Response,user=Depends(current_user)):
        def read(q):
            return {"items":pending_schedule(q,data.identities)}
        return run(name,user,[("schedule-status",i) for i in data.identities],response,read)

    @router.post("/{name}/schedule/review")
    def schedule_review(name:str,data:SchedulePlan,response:Response,user=Depends(current_user)):
        rows=[ScheduleChange(**r.model_dump()) for r in data.changes]
        return run(name,user,[("schedule-review",r.id) for r in rows],response,lambda q:review_schedule(q,rows))

    @router.post("/{name}/schedule/apply")
    def schedule_apply(name:str,data:ScheduleApply,response:Response,user=Depends(current_user)):
        if data.confirmed is not True:raise HTTPException(403,'Confirmation required',headers=HEADERS)
        rows=[ScheduleChange(**r.model_dump()) for r in data.changes]
        return require_applied(run(name,user,[("schedule-apply",r.id) for r in rows],response,
            lambda q:apply_schedule(q,rows,digest=data.digest,confirmed=data.confirmed)))

    @router.post("/{name}/transitions/review")
    def transition_review(name:str,data:TransitionPlan,response:Response,user=Depends(current_user)):
        rows=[JobTransition(**r.model_dump()) for r in data.changes]
        return run(name,user,[("review-"+r.action,r.id) for r in rows],response,lambda q:review_transitions(q,rows))

    @router.post("/{name}/transitions/apply")
    def transition_apply(name:str,data:TransitionApply,response:Response,user=Depends(current_user)):
        if data.confirmed is not True:raise HTTPException(403,'Confirmation required',headers=HEADERS)
        rows=[JobTransition(**r.model_dump()) for r in data.changes]
        return require_applied(run(name,user,[(r.action,r.id) for r in rows],response,
            lambda q:apply_transitions(q,rows,digest=data.digest,confirmed=data.confirmed)))
    return router
