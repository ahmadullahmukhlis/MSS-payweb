"""Reviewed experiment assignment management.

This API exposes stored assignments, not resolved feature eligibility.
Mount under trusted operator authentication and cookie CSRF protection.
"""
from dataclasses import asdict
from hashlib import sha256
import hmac
import json
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .pennant_variant_assignments import PersistentExperiment,AssignmentState
from .orm_tools import sync_call

HEADERS={"Cache-Control":"private, no-store"}

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)

class State(Strict):
    variant:str=Field(min_length=1,max_length=64)
    expires:int|None=Field(default=None,ge=0,lt=2**63)

class Change(Strict):
    subject:str=Field(min_length=1,max_length=160)
    expected:State|None
    replacement:State|None

class Plan(Strict):
    changes:list[Change]=Field(min_length=1,max_length=100)

class Apply(Plan):
    digest:str=Field(pattern=r"^[a-f0-9]{64}$")
    confirmed:bool

class Selection(Strict):
    subjects:list[str]=Field(min_length=1,max_length=100)

def _state(value):
    return None if value is None else AssignmentState(**value.model_dump())

def _document(value):
    return None if value is None else asdict(value)

def _plan(exp,changes):
    rows=[]
    for change in changes:
        exp._identity(change.subject)
        before,after=_state(change.expected),exp._state(_state(change.replacement))
        if before is None and after is None:raise ValueError("Empty transition")
        rows.append((change.subject,before,after))
    if len({r[0] for r in rows})!=len(rows):raise ValueError("Duplicate subject")
    return tuple(sorted(rows,key=lambda r:r[0]))

def _digest(exp,rows):
    data=[exp.rollout.namespace,exp.name,[(s,_document(b),_document(a)) for s,b,a in rows]]
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def variant_admin_router(experiment,current_user,authorize):
    if not isinstance(experiment,PersistentExperiment) or not callable(current_user) or not callable(authorize):
        raise TypeError("Experiment and explicit operator policy required")
    router=APIRouter(prefix="/features/admin/variants")

    def permit(actor,feature,subject,action,value=None):
        return actor is not None and sync_call(authorize,actor,experiment.rollout.namespace,
                    feature,subject,action,value) is True

    def run(response,fn):
        response.headers.update(HEADERS)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Assignment denied",headers=HEADERS) from None
        except ValueError:raise HTTPException(422,"Invalid assignment plan",headers=HEADERS) from None

    @router.post("/inventory")
    def inventory(data:Selection,response:Response,user=Depends(current_user)):
        return run(response,lambda:{"items":{s:_document(v) for s,v in experiment.assignment_inventory(
            data.subjects,actor=user,authorize=lambda a,n,s,op:permit(a,n,s,"read")).items()}})

    @router.post("/review")
    def review(data:Plan,response:Response,user=Depends(current_user)):
        def read():
            rows=_plan(experiment,data.changes)
            if any(not permit(user,experiment.name,s,"review",after) for s,_,after in rows):
                raise PermissionError()
            current=experiment.assignment_inventory([s for s,_,_ in rows],actor=user,
                    authorize=lambda a,n,s,op:permit(a,n,s,"read"))
            return {"ready":all(current[s]==before for s,before,_ in rows),
                    "digest":_digest(experiment,rows),
                    "changes":[{"subject":s,"current":_document(current[s]),"expected":_document(before),
                                "replacement":_document(after),"matches":current[s]==before} for s,before,after in rows]}
        return run(response,read)

    @router.post("/apply")
    def apply(data:Apply,response:Response,user=Depends(current_user)):
        def write():
            if data.confirmed is not True:raise PermissionError()
            rows=_plan(experiment,data.changes)
            if not hmac.compare_digest(_digest(experiment,rows),data.digest):raise ValueError()
            changed=experiment.compare_assignments(rows,actor=user,
                authorize=lambda a,n,s,v:permit(a,n,s,"change",v))
            if not changed:raise HTTPException(409,"Assignment state changed",headers=HEADERS)
            return {"changed":len(rows)}
        return run(response,write)
    return router
